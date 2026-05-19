#!/usr/bin/env python3
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

PYTHON_LIB_DIR = Path(sys.executable).resolve().parent.parent / "lib"
CV2_QT_DIR = PYTHON_LIB_DIR / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages" / "cv2" / "qt"
CV2_QT_PLATFORMS = CV2_QT_DIR / "plugins" / "platforms"
SYSTEM_FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

# OpenCV in this environment ships only the xcb Qt backend, while the desktop session is Wayland.
# Force xcb before Qt/cv2 are imported so display windows use the backend that actually exists.
if "QT_QPA_PLATFORM" not in os.environ and os.environ.get("DISPLAY") and CV2_QT_PLATFORMS.exists():
    if (CV2_QT_PLATFORMS / "libqxcb.so").exists():
        os.environ["QT_QPA_PLATFORM"] = "xcb"

if "QT_QPA_PLATFORM_PLUGIN_PATH" not in os.environ and CV2_QT_PLATFORMS.exists():
    os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(CV2_QT_PLATFORMS)

if "QT_QPA_FONTDIR" not in os.environ and SYSTEM_FONT_DIR.exists():
    os.environ["QT_QPA_FONTDIR"] = str(SYSTEM_FONT_DIR)

import cv2
import numpy as np
from modlib.apps import Annotator
from modlib.devices import AiCamera
from modlib.models import COLOR_FORMAT, MODEL_TYPE, Model
from modlib.models.post_processors import pp_od_yolo_ultralytics


class CustomYOLO(Model):
    def __init__(self, model_path: str, labels_path: str, input_size: int):
        model_type = MODEL_TYPE.RPK_PACKAGED if model_path.endswith(".rpk") else MODEL_TYPE.CONVERTED
        super().__init__(
            model_file=model_path,
            model_type=model_type,
            color_format=COLOR_FORMAT.RGB,
            preserve_aspect_ratio=False,
        )
        self.input_size = input_size
        labels = np.genfromtxt(labels_path, dtype=str, delimiter="\n")
        self.labels = np.atleast_1d(labels)

    def post_process(self, output_tensors):
        return pp_od_yolo_ultralytics(output_tensors, input_tensor_sz=self.input_size)


class DHTOverlayReader:
    def __init__(self, python_bin: str, interval_s: float):
        self.python_bin = python_bin
        self.interval_s = max(0.0, interval_s)
        self.last_read_monotonic = 0.0
        self.last_ok_monotonic = 0.0
        self.temperature_c = None
        self.humidity = None

    def update(self, now: float):
        if not self.python_bin or self.interval_s <= 0:
            return
        if now - self.last_read_monotonic < self.interval_s:
            return

        self.last_read_monotonic = now
        helper_code = """
import json
import time
import board
import adafruit_dht

sensor = adafruit_dht.DHT22(board.D4)
last_error = None
try:
    for _ in range(3):
        try:
            temp = sensor.temperature
            hum = sensor.humidity
            if temp is not None and hum is not None:
                print(json.dumps({"temperature_c": round(float(temp), 1), "humidity": round(float(hum), 1)}))
                raise SystemExit(0)
        except RuntimeError as exc:
            last_error = str(exc)
            time.sleep(0.8)
    raise RuntimeError(last_error or "No se pudo leer el DHT22")
finally:
    sensor.exit()
"""
        try:
            result = subprocess.run(
                [self.python_bin, "-c", helper_code],
                check=True,
                capture_output=True,
                text=True,
                timeout=5.0,
            )
            payload = result.stdout.strip()
            if not payload:
                return
            data = json.loads(payload)
            self.temperature_c = data.get("temperature_c")
            self.humidity = data.get("humidity")
            self.last_ok_monotonic = now
        except (OSError, subprocess.SubprocessError, json.JSONDecodeError):
            return

    def format_lines(self):
        if self.temperature_c is None or self.humidity is None:
            return ["Temp: --.- C", "Hum: --.- %"]

        lines = [
            f"Temp: {self.temperature_c:.1f} C",
            f"Hum: {self.humidity:.1f} %",
        ]
        if self.last_ok_monotonic and time.monotonic() - self.last_ok_monotonic > max(10.0, self.interval_s * 3):
            lines.append("Sensor sin actualizar")
        return lines


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Ejecuta un modelo YOLO exportado a IMX500.")
    parser.add_argument("--model", required=True, help="Ruta a packerOut.zip o network.rpk")
    parser.add_argument("--labels", required=True, help="Ruta a labels.txt")
    parser.add_argument("--fps", type=int, default=16, help="FPS objetivo.")
    parser.add_argument("--imgsz", type=int, default=384, help="Tamano del tensor de entrada usado al exportar.")
    parser.add_argument("--conf", type=float, default=0.5, help="Confianza minima.")
    parser.add_argument("--min-area", type=float, default=0.0, help="Area minima de caja en pixeles.")
    parser.add_argument(
        "--bbox-shrink",
        type=float,
        default=1.0,
        help="Escala visual de la caja respecto al centro. 1.0 no cambia nada, 0.7 la encoge un 30%%.",
    )
    parser.add_argument(
        "--camera-id",
        default="imx500-rpi-01",
        help="Identificador logico de la camara para la API.",
    )
    parser.add_argument(
        "--model-name",
        default="chinche_malva_v2",
        help="Nombre legible del modelo usado para la deteccion.",
    )
    parser.add_argument(
        "--show-count",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Muestra en pantalla el numero total de chinches detectadas.",
    )
    parser.add_argument(
        "--show-climate",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Muestra arriba a la derecha la temperatura y humedad del sensor DHT22.",
    )
    parser.add_argument(
        "--sensor-python",
        default=os.environ.get("CHINCHE_SENSOR_PYTHON", "/home/pi/mi_sensor/env/bin/python"),
        help="Python que tiene instaladas las librerias del sensor DHT22.",
    )
    parser.add_argument(
        "--sensor-interval",
        type=float,
        default=5.0,
        help="Segundos entre lecturas del sensor de temperatura y humedad.",
    )
    parser.add_argument(
        "--api-state-json",
        default="",
        help="Ruta opcional para guardar el ultimo estado en JSON para la API.",
    )
    parser.add_argument(
        "--api-snapshot-jpg",
        default="",
        help="Ruta opcional para guardar el ultimo frame anotado en JPG para la API.",
    )
    parser.add_argument(
        "--api-events-jsonl",
        default="",
        help="Ruta opcional para guardar un historico resumido en JSONL para la API.",
    )
    parser.add_argument(
        "--api-events-sqlite",
        default="",
        help="Ruta opcional para guardar eventos en SQLite para la API.",
    )
    parser.add_argument(
        "--api-frame-bin",
        default="",
        help="Ruta opcional para guardar el ultimo frame bruto para WebRTC.",
    )
    parser.add_argument(
        "--api-frame-meta-json",
        default="",
        help="Ruta opcional para guardar metadatos del ultimo frame bruto para WebRTC.",
    )
    parser.add_argument(
        "--api-write-interval",
        type=float,
        default=1.0,
        help="Segundos minimos entre escrituras de estado/snapshot para la API.",
    )
    parser.add_argument(
        "--api-frame-interval",
        type=float,
        default=0.08,
        help="Segundos minimos entre escrituras del frame vivo compartido para la web. 0 escribe frame en cada ciclo.",
    )
    parser.add_argument(
        "--api-event-interval",
        type=float,
        default=10.0,
        help="Segundos minimos entre eventos persistidos en JSONL. 0 lo desactiva.",
    )
    parser.add_argument(
        "--api-snapshot-interval",
        type=float,
        default=0.5,
        help="Segundos minimos entre snapshots JPG para la API. 0 escribe snapshot en cada ciclo.",
    )
    parser.add_argument(
        "--display",
        action=argparse.BooleanOptionalAction,
        default=False,
        help="Muestra la ventana de video. Desactivado por defecto para evitar fallos de Qt/OpenCV.",
    )
    parser.add_argument(
        "--status-interval",
        type=float,
        default=10.0,
        help="Segundos entre mensajes de estado en modo sin ventana. 0 desactiva el estado.",
    )
    parser.add_argument(
        "--max-seconds",
        type=float,
        default=0.0,
        help="Tiempo maximo de ejecucion. 0 mantiene la inferencia activa hasta interrumpirla.",
    )
    return parser


def shrink_detections(detections, factor: float):
    if factor >= 0.999:
        return detections
    if factor <= 0:
        raise ValueError("--bbox-shrink debe ser mayor que 0.")

    shrunk = detections.copy()
    x1 = shrunk.bbox[:, 0]
    y1 = shrunk.bbox[:, 1]
    x2 = shrunk.bbox[:, 2]
    y2 = shrunk.bbox[:, 3]
    cx = (x1 + x2) / 2
    cy = (y1 + y2) / 2
    half_w = (x2 - x1) * factor / 2
    half_h = (y2 - y1) * factor / 2
    shrunk.bbox[:, 0] = cx - half_w
    shrunk.bbox[:, 1] = cy - half_h
    shrunk.bbox[:, 2] = cx + half_w
    shrunk.bbox[:, 3] = cy + half_h
    return shrunk


def bbox_areas_xyxy(bboxes):
    widths = np.maximum(0.0, bboxes[:, 2] - bboxes[:, 0])
    heights = np.maximum(0.0, bboxes[:, 3] - bboxes[:, 1])
    return widths * heights


def nms_xyxy(detections, iou_threshold: float):
    if len(detections) <= 1:
        return detections
    if iou_threshold <= 0:
        return detections

    boxes = detections.bbox
    scores = detections.confidence
    x1 = boxes[:, 0]
    y1 = boxes[:, 1]
    x2 = boxes[:, 2]
    y2 = boxes[:, 3]
    areas = bbox_areas_xyxy(boxes)
    order = scores.argsort()[::-1]
    keep = []

    while order.size > 0:
        i = order[0]
        keep.append(i)
        if order.size == 1:
            break

        xx1 = np.maximum(x1[i], x1[order[1:]])
        yy1 = np.maximum(y1[i], y1[order[1:]])
        xx2 = np.minimum(x2[i], x2[order[1:]])
        yy2 = np.minimum(y2[i], y2[order[1:]])

        inter_w = np.maximum(0.0, xx2 - xx1)
        inter_h = np.maximum(0.0, yy2 - yy1)
        inter = inter_w * inter_h
        union = areas[i] + areas[order[1:]] - inter
        iou = np.where(union > 0, inter / union, 0.0)
        remaining = np.where(iou <= iou_threshold)[0]
        order = order[remaining + 1]

    return detections[np.array(keep, dtype=int)]


def draw_boxes_xyxy(image, detections, labels):
    image_h, image_w = image.shape[:2]
    for index in range(len(detections)):
        x1, y1, x2, y2 = [float(v) for v in detections.bbox[index]]
        if max(abs(x1), abs(y1), abs(x2), abs(y2)) <= 1.5:
            x1 *= image_w
            x2 *= image_w
            y1 *= image_h
            y2 *= image_h
        x1, y1, x2, y2 = [int(round(v)) for v in (x1, y1, x2, y2)]
        cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 255), 2, cv2.LINE_AA)
        label = labels[index] if index < len(labels) else str(index + 1)
        text_y = max(16, y1 - 8)
        cv2.putText(
            image,
            str(label),
            (x1, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 0, 0),
            2,
            cv2.LINE_AA,
        )
        cv2.putText(
            image,
            str(label),
            (x1, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255),
            1,
            cv2.LINE_AA,
        )


def climate_payload(climate):
    if climate is None:
        return {"temperature_c": None, "humidity_pct": None}
    return {
        "temperature_c": climate.temperature_c,
        "humidity_pct": climate.humidity,
    }


def serialize_detections(detections, labels, image_shape):
    image_h, image_w = image_shape[:2]
    boxes = []
    for index in range(len(detections)):
        label_index = int(detections.class_id[index]) if hasattr(detections, "class_id") else 0
        label = labels[label_index] if 0 <= label_index < len(labels) else "chinche_malva"
        x1, y1, x2, y2 = [float(v) for v in detections.bbox[index]]
        if max(abs(x1), abs(y1), abs(x2), abs(y2)) <= 1.5:
            x1 *= image_w
            x2 *= image_w
            y1 *= image_h
            y2 *= image_h
        boxes.append(
            {
                "id": index + 1,
                "label": str(label),
                "confidence": round(float(detections.confidence[index]), 4),
                "x1": round(x1, 2),
                "y1": round(y1, 2),
                "x2": round(x2, 2),
                "y2": round(y2, 2),
            }
        )
    return boxes


def atomic_write_text(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)


def atomic_write_jpg(path: Path, image):
    path.parent.mkdir(parents=True, exist_ok=True)
    ok, encoded = cv2.imencode(".jpg", image, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not ok:
        return
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_bytes(encoded.tobytes())
    tmp_path.replace(path)


def atomic_write_bytes(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_bytes(data)
    tmp_path.replace(path)


def ensure_sqlite_schema(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS detection_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                camera_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                model TEXT NOT NULL,
                total_detections INTEGER NOT NULL,
                temperature_c REAL,
                humidity_pct REAL,
                image_width INTEGER,
                image_height INTEGER,
                boxes_json TEXT NOT NULL
            )
            """
        )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_detection_events_timestamp
            ON detection_events (timestamp DESC)
            """
        )
        conn.commit()


def append_event_sqlite(db_path: Path, payload: dict):
    ensure_sqlite_schema(db_path)
    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO detection_events (
                camera_id, timestamp, model, total_detections,
                temperature_c, humidity_pct, image_width, image_height, boxes_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["camera_id"],
                payload["timestamp"],
                payload["model"],
                int(payload["total_detections"]),
                payload["temperature_c"],
                payload["humidity_pct"],
                payload["image_width"],
                payload["image_height"],
                json.dumps(payload["boxes"], ensure_ascii=True),
            ),
        )
        conn.commit()


def build_api_payload(args, detections, climate, image_shape, labels):
    climate_info = climate_payload(climate)
    return {
        "camera_id": args.camera_id,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "model": args.model_name,
        "total_detections": len(detections),
        "temperature_c": climate_info["temperature_c"],
        "humidity_pct": climate_info["humidity_pct"],
        "image_width": int(image_shape[1]),
        "image_height": int(image_shape[0]),
        "boxes": serialize_detections(detections, labels, image_shape),
    }


def main() -> int:
    args = build_parser().parse_args()

    if not Path(args.model).exists():
        raise FileNotFoundError(f"No existe: {args.model}")
    if not Path(args.labels).exists():
        raise FileNotFoundError(f"No existe: {args.labels}")

    device = AiCamera(frame_rate=args.fps)
    model = CustomYOLO(args.model, args.labels, input_size=args.imgsz)
    device.deploy(model)
    annotator = Annotator() if args.display else None
    climate = DHTOverlayReader(args.sensor_python, args.sensor_interval) if args.show_climate else None
    start_time = time.monotonic()
    last_status = start_time
    last_api_write = 0.0
    last_api_frame = 0.0
    last_api_event = 0.0
    last_api_snapshot = 0.0
    api_state_path = Path(args.api_state_json) if args.api_state_json else None
    api_snapshot_path = Path(args.api_snapshot_jpg) if args.api_snapshot_jpg else None
    api_events_path = Path(args.api_events_jsonl) if args.api_events_jsonl else None
    api_sqlite_path = Path(args.api_events_sqlite) if args.api_events_sqlite else None
    api_frame_bin_path = Path(args.api_frame_bin) if args.api_frame_bin else None
    api_frame_meta_path = Path(args.api_frame_meta_json) if args.api_frame_meta_json else None

    with device as stream:
        for frame in stream:
            if climate is not None:
                climate.update(time.monotonic())
            detections = frame.detections[frame.detections.confidence > args.conf]
            if args.min_area > 0:
                detections = detections[bbox_areas_xyxy(detections.bbox) >= args.min_area]
            detections = nms_xyxy(detections, iou_threshold=0.25)
            now = time.monotonic()
            display_detections = shrink_detections(detections, args.bbox_shrink)
            labels = [str(i + 1) for i in range(len(display_detections))]
            render_image = frame.image.copy()
            if args.display and len(display_detections) > 0:
                draw_boxes_xyxy(render_image, display_detections, labels)

            if args.show_count:
                text = f"Chinches malvas: {len(display_detections)}"
                text_color = (0, 255, 255) if len(display_detections) <= 5 else (0, 0, 255)
                text_y = render_image.shape[0] - 14
                cv2.putText(
                    render_image,
                    text,
                    (14, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 0, 0),
                    2,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    render_image,
                    text,
                    (14, text_y),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    text_color,
                    1,
                    cv2.LINE_AA,
                )

            if climate is not None:
                climate_lines = climate.format_lines()
                text_scale = 0.45
                line_height = 18
                top_y = 24
                right_margin = 14
                for index, climate_text in enumerate(climate_lines):
                    (text_w, _), _ = cv2.getTextSize(
                        climate_text,
                        cv2.FONT_HERSHEY_SIMPLEX,
                        text_scale,
                        1,
                    )
                    text_x = max(14, render_image.shape[1] - text_w - right_margin)
                    text_y = top_y + index * line_height
                    cv2.putText(
                        render_image,
                        climate_text,
                        (text_x, text_y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        text_scale,
                        (0, 0, 0),
                        2,
                        cv2.LINE_AA,
                    )
                    cv2.putText(
                        render_image,
                        climate_text,
                        (text_x, text_y),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        text_scale,
                        (0, 255, 255),
                        1,
                        cv2.LINE_AA,
                    )

            payload = build_api_payload(args, display_detections, climate, render_image.shape, model.labels)

            if api_frame_bin_path is not None and api_frame_meta_path is not None and (
                args.api_frame_interval <= 0 or now - last_api_frame >= args.api_frame_interval
            ):
                try:
                    atomic_write_bytes(api_frame_bin_path, render_image.tobytes())
                    atomic_write_text(
                        api_frame_meta_path,
                        json.dumps(
                            {
                                "width": int(render_image.shape[1]),
                                "height": int(render_image.shape[0]),
                                "channels": int(render_image.shape[2]) if render_image.ndim == 3 else 1,
                                "dtype": str(render_image.dtype),
                                "timestamp": payload["timestamp"],
                            },
                            ensure_ascii=True,
                        ),
                    )
                    last_api_frame = now
                except Exception as exc:
                    print(f"Error escribiendo frame compartido: {exc}", flush=True)

            if api_state_path and args.api_write_interval > 0 and now - last_api_write >= args.api_write_interval:
                atomic_write_text(api_state_path, json.dumps(payload, ensure_ascii=True, indent=2))
                if api_snapshot_path is not None and (
                    args.api_snapshot_interval <= 0 or now - last_api_snapshot >= args.api_snapshot_interval
                ):
                    atomic_write_jpg(api_snapshot_path, render_image)
                    last_api_snapshot = now
                last_api_write = now

            if api_events_path and args.api_event_interval > 0 and now - last_api_event >= args.api_event_interval:
                api_events_path.parent.mkdir(parents=True, exist_ok=True)
                with api_events_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(payload, ensure_ascii=True) + "\n")
                if api_sqlite_path is not None:
                    append_event_sqlite(api_sqlite_path, payload)
                last_api_event = now

            if args.display:
                frame.image[:] = render_image
                frame.display()
            elif args.status_interval > 0 and now - last_status >= args.status_interval:
                print(
                    f"[{time.strftime('%H:%M:%S')}] frames activos, detecciones={len(detections)}",
                    flush=True,
                )
                last_status = now

            if args.max_seconds > 0 and now - start_time >= args.max_seconds:
                print("Tiempo maximo alcanzado, cerrando camara.", flush=True)
                break

    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Interrumpido por el usuario, cerrando camara.", flush=True)
        raise SystemExit(130)
