# Despliegue final V2 ChincheMalva

## Estado final

La arquitectura ya ha quedado así:

```mermaid
flowchart LR
    A[Raspberry Pi<br/>IMX500 + DHT22] --> B[V2ChincheMalva Runtime]
    B --> C[FastAPI local :8090]
    C --> D[Tailscale]
    D --> E[VPS Hostinger Ubuntu]
    E --> F[Nginx publico]
    F --> G[https://chinches.caserita-j.es]
```

## Qué hace cada pieza

### Raspberry

La Raspberry hace el trabajo real:

- carga la IMX500
- ejecuta el modelo `chinche_malva_v2`
- lee temperatura y humedad
- guarda:
  - `data/latest_state.json`
  - `data/latest_snapshot.jpg`
  - `data/events.jsonl`
  - `data/events.db`
  - frame compartido en `/dev/shm`
- expone la API local en `:8090`

### VPS

La VPS hace de puerta pública:

- recibe peticiones HTTPS
- las pasa por `nginx` hacia la Raspberry usando Tailscale

## URLs públicas

Las URLs finales son:

- `https://chinches.caserita-j.es/`
- `https://chinches.caserita-j.es/health`
- `https://chinches.caserita-j.es/latest`
- `https://chinches.caserita-j.es/events`
- `https://chinches.caserita-j.es/stats`
- `https://chinches.caserita-j.es/live.jpg`
- `https://chinches.caserita-j.es/snapshot.jpg`
- `https://chinches.caserita-j.es/stream.mjpg`

## Qué devuelve cada endpoint

### `/health`

Sirve para ver si todo está vivo.

### `/latest`

Devuelve el último estado detectado:

- cámara
- timestamp
- modelo
- total de detecciones
- temperatura
- humedad
- cajas

### `/events`

Devuelve histórico resumido.

### `/stats`

Devuelve histórico preparado para analítica y gráficas.

### `/live.jpg`

Devuelve imagen viva generada al vuelo desde el frame compartido. Es la vía principal recomendada para frontend.

### `/snapshot.jpg`

Devuelve la última imagen.

### `/stream.mjpg`

Devuelve el stream en directo, pero queda como endpoint auxiliar. La portada web ya no depende de él como visualización principal.

### `/`

Devuelve una pagina web sencilla con:

- stream en directo
- metadatos actuales
- historico reciente

## Ficheros importantes

- [config/runtime.env](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/config/runtime.env:1)
- [Lanzar_V2_Camara_API.sh](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/Lanzar_V2_Camara_API.sh:1)
- [camera_api/app.py](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/camera_api/app.py:1)
- [Runtime/scripts/run_imx500_yolo.py](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/Runtime/scripts/run_imx500_yolo.py:1)
- [deploy/v2-chinchemalva-api.service](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/deploy/v2-chinchemalva-api.service:1)

## Configuracion

Los valores de despliegue ya no quedan repartidos entre varios scripts. Ahora se centralizan en:

- `config/runtime.env`
- `deploy/generar_nginx_conf.sh`

Desde ahi puedes cambiar:

- rutas de Python de inferencia y sensor
- `FPS`, `CONF`, `MIN_AREA`, `BBOX_SHRINK`
- `API_HOST` y `API_PORT`
- `CAMERA_ID` y `MODEL_NAME`
- `TAILSCALE_BACKEND_HOST` y `PUBLIC_DOMAIN`

## Datos y logs

- estado actual:
  [latest_state.json](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/data/latest_state.json:1)
- snapshot actual:
  [latest_snapshot.jpg](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/data/latest_snapshot.jpg)
- histórico:
  [events.jsonl](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/data/events.jsonl:1)
- base local SQLite:
  [events.db](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/data/events.db)
- logs:
  [runtime.log](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/data/logs/runtime.log:1)
  [api.log](/home/pi/Desktop/Proyecto2026/V2ChincheMalva/data/logs/api.log:1)

## Arranque automático

Se ha preparado un servicio `systemd` para que arranque solo al encender la Raspberry:

- `v2-chinchemalva-api.service`

## Comandos útiles en la Raspberry

### Ver estado del servicio

```bash
systemctl status v2-chinchemalva-api --no-pager
```

### Ver logs en directo

```bash
journalctl -u v2-chinchemalva-api -f
```

### Reiniciar servicio

```bash
sudo systemctl restart v2-chinchemalva-api
```

### Parar servicio

```bash
sudo systemctl stop v2-chinchemalva-api
```

### Arrancar servicio

```bash
sudo systemctl start v2-chinchemalva-api
```

## Comandos útiles en la VPS

### Probar el proxy local

```bash
curl http://127.0.0.1/health
curl http://127.0.0.1/latest
```

### Probar el dominio público

```bash
curl https://chinches.caserita-j.es/health
curl https://chinches.caserita-j.es/latest
```

### Recargar nginx

```bash
sudo nginx -t
sudo systemctl reload nginx
```

## Renovación del certificado

El certificado de Let's Encrypt ya quedó configurado con renovación automática por `certbot`.

Comprobación manual:

```bash
certbot renew --dry-run
```

## Cómo consumen esto otros sistemas

Cualquier frontend o backend externo puede consumir:

- `GET /latest`
- `GET /events`
- `GET /stats`
- `GET /live.jpg`
- `GET /snapshot.jpg`
- `GET /stream.mjpg`

No hace falta tocar las carpetas de tus compañeros para que eso exista.

## Recomendación práctica

Para presentar el proyecto:

1. deja la Raspberry encendida
2. comprueba que Tailscale está arriba
3. comprueba que el servicio `v2-chinchemalva-api` está activo
4. abre:
   - `https://chinches.caserita-j.es/latest`
   - `https://chinches.caserita-j.es/`

## Siguiente mejora opcional

Las mejoras lógicas a partir de aquí serían:

- token o auth para proteger la API
- snapshots por evento
- endpoint con métricas agregadas
- integración directa de cajas y frame en un único canal si hiciera falta más sincronía
