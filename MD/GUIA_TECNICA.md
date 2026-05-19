# Guia Tecnica V2 ChincheMalva

## Resumen

Esta carpeta empaqueta la version `v2` de deteccion de chinche malva para IMX500 con:

- modelo `network.rpk`
- etiquetas
- runtime Python
- lanzadores visuales y seguros
- soporte de overlay para DHT22
- configuracion central en `config/runtime.env`

## Estructura

```text
V2ChincheMalva/
├── MD/
│   ├── LEEME_PRIMERO.md
│   ├── GUIA_FACIL.md
│   ├── GUIA_TECNICA.md
│   ├── GUIA_API_V2.md
│   └── ...
├── config/
│   ├── runtime.env
│   └── runtime.env.example
├── Lanzadores/
│   ├── V2_Visual.sh
│   ├── V2_Visual_Sensible.sh
│   ├── V2_Visual_Intermedio.sh
│   ├── V2_Visual_Equilibrado.sh
│   ├── V2_Visual_Preciso.sh
│   ├── V2_Seguro.sh
│   ├── V2_Visual_Sensible.desktop
│   └── V2_Seguro.desktop
├── Modelo/
│   └── best_imx_model/
│       ├── best_imx.onnx
│       ├── best_imx.pbtxt
│       ├── dnnParams.xml
│       ├── labels.txt
│       ├── packerOut.zip
│       └── pack/network.rpk
├── Runtime/
│   ├── Ejecutar_V2_ChincheMalva_IMX500.sh
│   └── scripts/run_imx500_yolo.py
├── Sensor/
│   └── test_dht.py
├── logs/
└── data/
```

## Flujo tecnico

```mermaid
flowchart LR
    A[Launcher shell o desktop] --> B[Runtime/Ejecutar_V2_ChincheMalva_IMX500.sh]
    B --> C[PYTHON_IMX desde config/runtime.env]
    C --> D[run_imx500_yolo.py]
    D --> E[AiCamera frame loop]
    E --> F[pp_od_yolo_ultralytics]
    F --> G[confidence filter]
    G --> H[min-area filter]
    H --> I[NMS local]
    I --> J[bbox shrink visual]
    J --> K[Annotator y cv2]
    D --> L[SENSOR_PYTHON desde config/runtime.env]
    L --> M[DHT22 board.D4]
    M --> K
```

## Parametros actuales relevantes

- `FPS=12`
- `IMGSZ=384`
- `BBOX_SHRINK=0.35` en modo visual
- `CONF` variable segun lanzador
- `MIN_AREA` variable segun lanzador

Perfiles:

- `Sensible`: `CONF=0.30`, `MIN_AREA=0`
- `Intermedio`: `CONF=0.35`, `MIN_AREA=25`
- `Equilibrado`: `CONF=0.45`, `MIN_AREA=60`
- `Preciso`: `CONF=0.60`, `MIN_AREA=100`

## Detalles de runtime

El script [`Runtime/scripts/run_imx500_yolo.py`](./Runtime/scripts/run_imx500_yolo.py) hace lo siguiente:

- fuerza Qt a `xcb` para evitar el fallo de `wayland`
- carga `network.rpk` y `labels.txt`
- fija `input_tensor_sz=384` en el postprocesado YOLO
- filtra detecciones por confianza y area
- aplica NMS adicional en CPU para quitar duplicados
- encoge visualmente las cajas para compensar cajas generosas del modelo
- dibuja IDs numericos por deteccion
- dibuja el contador total abajo a la izquierda
- dibuja temperatura y humedad arriba a la derecha

## Sensor

El overlay de clima no importa `adafruit_dht` dentro del mismo entorno de IMX. En su lugar:

1. `run_imx500_yolo.py` invoca `SENSOR_PYTHON` definido en `config/runtime.env`
2. ese Python hace una lectura corta del DHT22 en `board.D4`
3. devuelve JSON con temperatura y humedad
4. el runtime reutiliza el ultimo valor bueno si una lectura puntual falla

Esto reduce el acoplamiento entre el entorno de inferencia y el entorno del sensor.

## Dependencias externas

La carpeta es funcional como paquete de proyecto, pero sigue dependiendo de:

- `PYTHON_IMX` definido en `config/runtime.env`
  Entorno Python con `opencv`, `modlib`, soporte IMX500 y demas dependencias de inferencia.

- `SENSOR_PYTHON` definido en `config/runtime.env`
  Entorno Python con `adafruit_dht`, `board`, `blinka` y acceso GPIO.

- hardware:
  - Raspberry Pi
  - camara IMX500
  - sensor DHT22 conectado en `GPIO4 / board.D4`

## Logs

Los lanzadores visuales y seguros escriben en:

- `logs/imx500_launch_visual.log`
- `logs/imx500_launch_safe.log`

La API y el runtime con `Lanzar_V2_Camara_API.sh` escriben en:

- `data/logs/runtime.log`
- `data/logs/api.log`

## Punto de entrada recomendado

Para validacion funcional:

- `Lanzadores/V2_Visual_Sensible.desktop`

Para ejecucion estable sin GUI:

- `Lanzadores/V2_Seguro.desktop`
