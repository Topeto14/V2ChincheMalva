# Guia API V2 ChincheMalva

## Qué te he dejado

Dentro de [V2ChincheMalva](</home/pi/Desktop/Proyecto2026/V2ChincheMalva>) ahora tienes una base nueva para publicar la cámara y los datos sin tocar nada de tus compañeros:

- [camera_api/app.py](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/camera_api/app.py:1)
- [camera_api/requirements.txt](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/camera_api/requirements.txt:1)
- [Lanzar_V2_Camara_API.sh](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/Lanzar_V2_Camara_API.sh:1)

## Qué hace

El runtime de detección ahora puede guardar:

- último estado JSON
- último snapshot JPG
- histórico resumido en JSONL
- histórico en SQLite
- último frame compartido en memoria para el visor web

La API FastAPI expone:

- `GET /`
- `GET /health`
- `GET /latest`
- `GET /live.jpg`
- `GET /snapshot.jpg`
- `GET /stream.mjpg`
- `GET /events`
- `GET /stats`

## Cómo funciona

```mermaid
flowchart LR
    A[IMX500 + runtime deteccion] --> B[data/latest_state.json]
    A --> C[data/latest_snapshot.jpg]
    A --> D[data/events.jsonl]
    A --> J[/dev/shm frame compartido]
    B --> E[FastAPI]
    C --> E
    D --> E
    J --> E
    E --> F[/]
    E --> G[/latest]
    E --> H[/live.jpg]
    E --> I[/snapshot.jpg]
    E --> K[/stream.mjpg]
    E --> L[/events]
    E --> M[/stats]
```

## Cómo arrancarlo

El lanzador preparado es:

- [Lanzar_V2_Camara_API.sh](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/Lanzar_V2_Camara_API.sh:1)

Lanza dos cosas:

1. la detección en segundo plano
2. la API en `0.0.0.0:8090`

## URLs

En local:

- `http://127.0.0.1:8090/`
- `http://127.0.0.1:8090/health`
- `http://127.0.0.1:8090/latest`
- `http://127.0.0.1:8090/live.jpg`
- `http://127.0.0.1:8090/snapshot.jpg`
- `http://127.0.0.1:8090/stream.mjpg`
- `http://127.0.0.1:8090/events`
- `http://127.0.0.1:8090/stats`

En red local:

- `http://IP_DE_TU_RASPBERRY:8090/`
- `http://IP_DE_TU_RASPBERRY:8090/latest`
- `http://IP_DE_TU_RASPBERRY:8090/live.jpg`

## Qué devuelve `latest`

Ejemplo:

```json
{
  "camera_id": "imx500-rpi-01",
  "timestamp": "2026-05-11T20:15:00",
  "model": "chinche_malva_v2",
  "total_detections": 2,
  "temperature_c": 23.0,
  "humidity_pct": 74.4,
  "image_width": 640,
  "image_height": 480,
  "boxes": [
    {
      "id": 1,
      "label": "chinche_malva",
      "confidence": 0.61,
      "x1": 120.0,
      "y1": 90.0,
      "x2": 145.0,
      "y2": 116.0
    }
  ]
}
```

## Para qué les sirve a tus compañeros

Sin tocar sus carpetas, ya pueden:

- pedir `/latest` para extraer metadatos
- pedir `/events` para histórico
- pedir `/stats` para gráficas o resúmenes
- usar `live.jpg` para la imagen viva
- usar `/` si quieren una demo rápida ya montada

## Siguiente paso cuando tengas la VPS

1. Instalar `Nginx` en la VPS.
2. Publicar un dominio o subdominio.
3. Hacer proxy a la Raspberry.
4. Si tu red no permite acceso directo, usar túnel.

## Nota importante

Esta guía nació como base inicial. A día de hoy el sistema ya evolucionó y la publicación final buena no es `stream.mjpg` como visor principal, sino:

- `live.jpg` para imagen rápida
- `/latest` para cajas y metadatos
- `/` para la demo completa

`stream.mjpg` se mantiene como endpoint auxiliar, pero no es la vía principal recomendada para frontend.
