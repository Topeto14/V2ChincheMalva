# Estado Final Del Visor Web

Fecha de cierre: `12 de mayo de 2026`

## Objetivo

Dejar la web de `V2ChincheMalva` funcionando de forma usable para el TFG:

- ver la camara casi en directo
- mostrar el total de chinches malvas detectadas
- mostrar una caja por cada chinche con su `id`
- evitar congelaciones
- evitar cajas desplazadas
- evitar arranques duplicados del runtime

## URL principal

- `https://chinches.caserita-j.es/`

## Como ha quedado

- La vista principal usa `Directo rapido`.
- El frame visible sale desde `live.jpg`.
- La imagen viva se genera desde frame compartido en memoria.
- La caja se dibuja en la web sobre el canvas.
- El contador, temperatura y humedad salen desde `/latest`.
- El historico y las graficas van por rutas separadas.

## Problemas que habia

### 1. La imagen se congelaba

Causa:

- la web dependia primero de `snapshot.jpg`
- luego de pruebas con `MJPEG`
- y eso detras de `nginx` y `HTTPS` era poco fiable

Solucion:

- se paso a usar `live.jpg`
- ese `live.jpg` se genera al vuelo desde el frame compartido

### 2. La caja salia desplazada

Causa:

- el postproceso estaba mezclando escalas
- y ademas las cajas del modelo llegaban normalizadas

Solucion:

- las cajas se convierten correctamente a pixeles antes de dibujarse y antes de enviarse a la web

### 3. La caja no se veia aunque detectaba

Causa:

- las coordenadas venian entre `0` y `1`
- se estaban pintando como si fueran pixeles

Solucion:

- conversion correcta a ancho y alto reales de imagen

### 4. La caja temblaba cuando la chinche estaba quieta

Causa:

- la deteccion de un objeto pequeno baila algunos pixeles entre lecturas

Solucion:

- suavizado visual en la web
- cuando apenas se mueve, la caja se estabiliza

### 5. La caja iba lenta cuando la chinche se movia

Causa:

- la posicion de la caja compartia refresco con analitica e historico
- eso introducia retraso

Solucion:

- `/latest` se separo del refresco de `/events` y `/stats`
- el canal rapido de caja va por su cuenta
- el suavizado pasa a modo rapido cuando detecta movimiento

### 6. Aparecian dos runtimes

Causa:

- al reiniciar, algun proceso previo podia quedarse vivo unos segundos

Solucion:

- el lanzador limpia procesos previos
- espera a que desaparezcan
- y luego arranca de nuevo

Estado final comprobado:

- `1` runtime `run_imx500_yolo.py`
- `1` proceso `uvicorn`

## Ajustes finales importantes

### Runtime

- `FPS=12`
- `CONF=0.30`
- `MIN_AREA=0`
- `bbox-shrink=0.35`
- `API_WRITE_INTERVAL=0.15`
- `API_FRAME_INTERVAL=0.08`

### Web

- modo principal: `Directo rapido`
- refresco rapido de `/latest`
- refresco lento y separado para analitica
- caja con `id`
- caja estable en quietud
- caja rapida en movimiento
- analitica con accesos rapidos de rango:
  - `Ultima 1h`
  - `Ultimas 6h`
  - `Ultimas 24h`
  - `Hoy`
- analitica con resumen visible del periodo seleccionado
- analitica con duracion visible del rango
- control `Resolucion` para elegir cuanta carga de puntos mostrar en la grafica

### Analitica

La parte de analitica queda pensada para que el rango temporal se entienda de un vistazo:

- se puede poner un rango exacto con `Desde` y `Hasta`
- se puede cambiar rapido con botones de periodo
- la web muestra un bloque `Periodo seleccionado`
- tambien resume:
  - `Desde`
  - `Hasta`
  - `Duracion`
  - `Resolucion`

Comportamiento:

- si usas un boton rapido, queda marcado visualmente
- si cambias `Desde` o `Hasta` a mano, se desmarca el boton rapido
- `Resolucion` controla cuántos puntos intenta dibujar la grafica
- más resolucion:
  - más detalle
  - pero una grafica más cargada

### Umbrales visuales del estado

#### Detecciones

- verde: menos de `3`
- amarillo: de `3` a `5`
- rojo: `6` o más

#### Temperatura

- verde: `18 C` a `28 C`
- amarillo: `15 C` a `18 C` o `28 C` a `30 C`
- rojo: menos de `15 C` o más de `30 C`

#### Humedad

- verde: `45 %` a `70 %`
- amarillo: `35 %` a `45 %` o `70 %` a `80 %`
- rojo: menos de `35 %` o más de `80 %`

Estos límites están definidos en el dashboard para poder cambiarlos fácilmente si más adelante queréis adaptar el criterio biológico o de demo.

## Endpoints utiles

- `/`
- `/health`
- `/latest`
- `/events`
- `/stats`
- `/live.jpg`
- `/snapshot.jpg`
- `/stream.mjpg`

## Si algo vuelve a ir mal

### Si se congela la imagen

Revisar:

- servicio `v2-chinchemalva-api`
- si `live.jpg` responde
- si el navegador tiene cache vieja

### Si no sale caja

Revisar:

- si `/latest` devuelve `boxes`
- si `total_detections` es mayor que `0`

### Si vuelve a haber doble runtime

Revisar:

- `systemctl status v2-chinchemalva-api --no-pager`
- `ps -ef | grep run_imx500_yolo.py`

## Comandos utiles

```bash
systemctl status v2-chinchemalva-api --no-pager
journalctl -u v2-chinchemalva-api -f
sudo systemctl restart v2-chinchemalva-api
```

## Resumen corto

El visor web ya queda apto para demo:

- imagen casi en directo
- caja visible y sincronizada
- `id` por chinche
- contador de chinches
- temperatura y humedad
- historico y analitica con rango temporal mas intuitivo
- despliegue publico en `HTTPS`
