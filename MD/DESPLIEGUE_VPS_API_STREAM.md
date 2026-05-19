# Despliegue de V2ChincheMalva en VPS con imagen viva y API

## Objetivo

Quieres esto:

- no tocar [FrotendProyectoInter](</home/pi/Desktop/Proyecto2026/FrotendProyectoInter>)
- no tocar [ProyectoFinalSensores](</home/pi/Desktop/Proyecto2026/ProyectoFinalSensores>)
- dejar [V2ChincheMalva](</home/pi/Desktop/Proyecto2026/V2ChincheMalva>) funcionando por su cuenta
- poder encender la IMX500 en la Raspberry y verla en directo
- exponer una API para que luego tus compañeros, si quieren, lean datos desde fuera

## Respuesta corta

La opción más sencilla es esta:

1. La inferencia sigue corriendo en la Raspberry.
2. La Raspberry expone una API propia de `V2ChincheMalva`.
3. Esa API expone imagen viva, metadatos y endpoints auxiliares.
4. Una VPS pública hace de puerta de entrada.
5. Tus compañeros consumen la API pública sin tocar sus carpetas.

## Qué NO haría

- No movería la inferencia IMX500 a una VPS.
- No intentaría correr la cámara en AWS o en un contenedor remoto.
- No metería el vídeo en MariaDB.
- No haría que el backend de tus compañeros dependa ya de tu cámara.

La IMX500 tiene que seguir en la Raspberry porque el hardware está ahí.

## Arquitectura más simple

```mermaid
flowchart LR
    A[Raspberry Pi<br/>IMX500 + V2ChincheMalva] --> B[API propia Python]
    B --> C[Imagen viva live.jpg]
    B --> D[JSON con metadatos]
    B --> E[Tunel o proxy a VPS]
    E --> F[VPS publica]
    F --> G[Usuarios o frontend externo]
```

## Qué corre en cada sitio

### En la Raspberry

Aquí debe correr todo lo que toca hardware:

- IMX500
- detección de chinches
- lectura del sensor DHT22
- generación del stream
- generación de metadatos
- API local

### En la VPS

Aquí solo pondría:

- un proxy inverso
- HTTPS
- un dominio o subdominio
- si quieres, autenticación básica o token

La VPS no hace inferencia. Solo expone de forma limpia lo que sale de la Raspberry.

## La solución más sencilla de verdad

Hay dos formas fáciles.

### Opción A. Raspberry pública

La Raspberry expone directamente:

- `http://IP_RASPBERRY:8090/live.jpg`
- `http://IP_RASPBERRY:8090/latest`

Ventajas:

- es la más simple
- no necesitas VPS

Problemas:

- necesitas abrir puertos
- depende de tu red
- peor para enseñar en un TFG

### Opción B. Raspberry privada + VPS pública

La Raspberry corre la API localmente y se conecta a la VPS.

La VPS publica:

- `https://chinches.tudominio.com/live.jpg`
- `https://chinches.tudominio.com/latest`

Ventajas:

- más limpio
- más presentable
- acceso desde fuera de casa o clase

Problemas:

- necesitas una VPS
- hay que montar un túnel o proxy

## Mi recomendación

Para ti: `Opción B`.

Es la más ordenada para el TFG y no depende de tocar lo de tus compañeros.

## Stack recomendado

### En la Raspberry

Usaría:

- `FastAPI`
- `uvicorn`
- tu script actual de detección adaptado a servicio
- `live.jpg` como imagen viva principal
- `stream.mjpg` solo como endpoint auxiliar

### En la VPS

Usaría:

- `Nginx`
- `Caddy` o `Nginx` con HTTPS
- opcionalmente `Tailscale` o `Cloudflare Tunnel`

## Qué es más sencillo: VPS o host

Si por "host" te refieres a un hosting web típico, no.

No usaría un hosting compartido.

Usaría una `VPS` porque te deja:

- abrir puertos
- poner Nginx
- hacer proxy
- dejar endpoints públicos
- controlar todo

### Resumen

- hosting compartido: no
- VPS: sí

## Cómo sería la API de V2ChincheMalva

Yo haría algo así:

### Estado

- `GET /health`
  Devuelve si el servicio está vivo.

- `GET /latest`
  Devuelve el último estado detectado.

Ejemplo:

```json
{
  "camera_id": "imx500-rpi-01",
  "timestamp": "2026-05-11T19:10:00",
  "model": "chinche_malva_v2",
  "total_detections": 2,
  "temperature_c": 23.0,
  "humidity_pct": 74.4,
  "boxes": [
    { "id": 1, "label": "chinche_malva", "confidence": 0.61, "x1": 120, "y1": 90, "x2": 145, "y2": 116 },
    { "id": 2, "label": "chinche_malva", "confidence": 0.58, "x1": 230, "y1": 110, "x2": 257, "y2": 138 }
  ]
}
```

### Imagen y vídeo

- `GET /snapshot.jpg`
  Devuelve una imagen actual.

- `GET /live.jpg`
  Devuelve la imagen viva principal recomendada para frontend.

- `GET /stream.mjpg`
  Devuelve el stream en directo, pero queda como opción secundaria.

### Histórico local opcional

- `GET /events`
  Devuelve los últimos eventos guardados en local.

## Qué formato de stream usar

La opción más práctica acabó siendo `live.jpg` para frontend y `MJPEG` como respaldo.

Resultado final recomendado:

- `live.jpg` para la imagen viva
- `/latest` para cajas y metadatos
- `/stream.mjpg` solo si alguien quiere hacer pruebas con MJPEG

## Cómo lo verían desde fuera

Tus compañeros o cualquier cliente podrían usar:

- navegador:
  - `https://tu-vps/live.jpg`
  - `https://tu-vps/latest`

- frontend:
  - `fetch('/latest')`
  - refresco de `<img src="/live.jpg?t=...">`

- backend:
  - llamadas HTTP normales a tu API

## Cómo conectar Raspberry y VPS

Tienes tres caminos.

### Camino 1. Abrir puertos en tu router

La Raspberry expone el puerto y la VPS no hace falta.

No te lo recomiendo salvo que sea para pruebas rápidas.

### Camino 2. Reverse SSH tunnel

La Raspberry abre un túnel saliente a la VPS.

Ventajas:

- no tienes que abrir puertos en casa
- útil si la Raspberry está detrás de NAT

Desventajas:

- algo más delicado de mantener

### Camino 3. Tailscale o Cloudflare Tunnel

Es probablemente lo más cómodo si no quieres pelearte con NAT.

Ventajas:

- más sencillo que abrir puertos
- más limpio

Desventajas:

- dependes de un servicio externo

## Recomendación realista

Si quieres algo sencillo y estable:

1. `FastAPI` en Raspberry
2. `Nginx` en VPS
3. `Cloudflare Tunnel` o `reverse SSH tunnel`

Eso te evita tocar routers y sigue siendo serio para presentar.

## Cómo guardar datos para que ellos los extraigan

Aunque no quieras tocar su backend ahora, tu API debería ya exponer datos limpios.

Como mínimo:

- `timestamp`
- `camera_id`
- `total_detections`
- `temperature_c`
- `humidity_pct`
- `model`
- `boxes`

Así luego ellos podrán:

- leerlo desde frontend
- leerlo desde backend
- guardarlo donde quieran

## Si quieres también guardar histórico tú solo

Puedes hacerlo sin tocar nada suyo.

Opciones:

### Opción simple

Guardar JSONL o CSV en la Raspberry:

- `data/events.jsonl`
- `data/metrics.csv`

### Opción mejor

Guardar en una pequeña base local:

- `SQLite`

Eso te permite tener:

- histórico
- filtros por fecha
- exportación

Yo usaría `SQLite` si quieres tener una solución limpia sin depender aún de MariaDB.

## Estructura que te recomiendo en V2ChincheMalva

```text
V2ChincheMalva/
├── Runtime/
├── Modelo/
├── Sensor/
├── Lanzadores/
├── camera_api/
│   ├── app.py
│   ├── stream.py
│   ├── state.py
│   ├── storage.py
│   └── requirements.txt
├── data/
│   ├── snapshots/
│   ├── events.db
│   └── logs/
└── docs/
```

## Flujo interno recomendado

```mermaid
sequenceDiagram
    participant Cam as IMX500
    participant Run as runtime deteccion
    participant API as FastAPI
    participant DB as SQLite local
    participant VPS as VPS publica
    participant Cli as Cliente externo

    Cam->>Run: frames
    Run->>API: ultimo frame + boxes + clima
    API->>DB: guarda evento resumido
    Cli->>VPS: pide latest o stream
    VPS->>API: reenvia peticion
    API-->>VPS: stream o JSON
    VPS-->>Cli: respuesta publica
```

## Seguridad mínima

No dejaría la API abierta sin nada.

Como mínimo:

- token en cabecera para endpoints JSON
- auth básica o token para stream
- HTTPS en VPS

## Qué puede consumir luego el equipo

Tu API debería ser autosuficiente.

Ellos podrían hacer:

- `GET /latest` para paneles
- `GET /events` para históricos
- `GET /live.jpg` para imagen viva
- `GET /snapshot.jpg` para miniaturas
- `GET /stream.mjpg` como endpoint auxiliar

## Plan recomendado por fases

### Fase 1. Solo Raspberry

1. Crear `FastAPI` dentro de `V2ChincheMalva`.
2. Sacar:
   - `/health`
   - `/latest`
   - `/live.jpg`
   - `/snapshot.jpg`
   - `/stream.mjpg`
3. Comprobar que funciona en la red local.

### Fase 2. Publicarlo fuera

1. Montar una VPS pequeña.
2. Configurar Nginx.
3. Conectar Raspberry y VPS con túnel.
4. Exponer subdominio público.

### Fase 3. Histórico

1. Guardar eventos en SQLite.
2. Exponer `/events`.
3. Añadir filtros por fecha.

### Fase 4. Integración con el resto

1. Pasar a tus compañeros la documentación de la API.
2. Que ellos la consuman desde su frontend o backend si quieren.

## Mi recomendación final

Si quieres lo más sencillo y sin tocar nada de tus compañeros:

- deja la inferencia en la Raspberry
- crea una `FastAPI` dentro de `V2ChincheMalva`
- expón imagen viva y metadatos JSON
- publica eso a través de una VPS con Nginx y túnel

Esa es la solución más limpia, separada y defendible para el TFG.

## Siguiente paso práctico

El siguiente paso correcto sería que yo te deje hecho dentro de `V2ChincheMalva`:

1. el esqueleto `camera_api/`
2. un `app.py` con:
   - `/health`
   - `/latest`
   - `/live.jpg`
   - `/snapshot.jpg`
   - `/stream.mjpg`
3. una guía de despliegue en VPS con Nginx

Si quieres, hago eso directamente en la siguiente iteración.
