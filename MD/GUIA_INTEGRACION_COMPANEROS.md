# Guia De Integracion Para Frontend Y Backend

Fecha: `12 de mayo de 2026`

## Para que sirve este documento

Esta guia es para que el resto del equipo pueda conectarse a la API de `V2ChincheMalva` y usar sus datos en:

- el `frontend`
- el `backend`
- la `base de datos`

La idea es simple:

- la Raspberry detecta chinches malvas
- la API publica imagen y metadatos
- vuestro backend recoge esos datos
- vuestro frontend los muestra

## URL base

La API publica esta URL base:

```text
https://chinches.caserita-j.es
```

## Endpoints importantes

### 1. Estado actual

```text
GET /latest
```

URL completa:

```text
https://chinches.caserita-j.es/latest
```

Sirve para:

- saber cuantas chinches hay ahora mismo
- saber temperatura y humedad actuales
- saber las cajas detectadas

Ejemplo de respuesta:

```json
{
  "camera_id": "imx500-rpi-01",
  "timestamp": "2026-05-12T03:17:48",
  "model": "chinche_malva_v2",
  "total_detections": 1,
  "temperature_c": 22.8,
  "humidity_pct": 63.1,
  "image_width": 640,
  "image_height": 480,
  "boxes": [
    {
      "id": 1,
      "label": "chinche_malva",
      "confidence": 0.8516,
      "x1": 307.2,
      "y1": 369.6,
      "x2": 377.6,
      "y2": 422.4
    }
  ]
}
```

Campos importantes:

- `camera_id`: identificador de la cámara
- `timestamp`: momento de la lectura
- `model`: modelo usado
- `total_detections`: número total de chinches detectadas
- `temperature_c`: temperatura actual
- `humidity_pct`: humedad actual
- `boxes`: lista de cajas detectadas

### 2. Historico reciente

```text
GET /events
```

URL completa:

```text
https://chinches.caserita-j.es/events
```

Sirve para:

- guardar historico
- poblar base de datos
- hacer tablas o informes

Parametros utiles:

- `limit`
- `date_from`
- `date_to`

Ejemplos:

```text
https://chinches.caserita-j.es/events?limit=50
https://chinches.caserita-j.es/events?limit=200&date_from=2026-05-12T00:00:00&date_to=2026-05-12T23:59:59
```

### 3. Resumen y graficas

```text
GET /stats
```

URL completa:

```text
https://chinches.caserita-j.es/stats
```

Sirve para:

- graficas
- medias
- máximos
- tendencias

Parametros utiles:

- `limit`
- `date_from`
- `date_to`

### 4. Salud del servicio

```text
GET /health
```

URL completa:

```text
https://chinches.caserita-j.es/health
```

Sirve para:

- comprobar si la API está viva
- saber si hay snapshot
- saber si hay frame compartido

### 5. Imagen viva

```text
GET /live.jpg
```

URL completa:

```text
https://chinches.caserita-j.es/live.jpg
```

Sirve para:

- mostrar la imagen actual
- refrescarla desde frontend

### 6. Snapshot

```text
GET /snapshot.jpg
```

Sirve como imagen puntual de respaldo.

### 7. Stream MJPEG

```text
GET /stream.mjpg
```

Sirve si alguien quiere probar stream clásico, pero para integración normal se recomienda:

- `live.jpg` para imagen
- `/latest` para cajas y metadatos

## Que os recomiendo usar

### Para backend

Usar sobre todo:

- `/latest`
- `/events`
- `/stats`
- `/health`

### Para frontend

Usar sobre todo:

- `/live.jpg`
- `/latest`
- `/stats`

## Recomendacion de integracion

## Opcion 1. Integracion simple

La más fácil.

### Backend

Cada cierto tiempo:

1. llamar a `/latest`
2. guardar la lectura en vuestra base de datos

Por ejemplo cada:

- `2 segundos`
- o `5 segundos`

Campos recomendados para guardar:

- `camera_id`
- `timestamp`
- `model`
- `total_detections`
- `temperature_c`
- `humidity_pct`

Y si queréis guardar detalle de cajas:

- `box_id`
- `label`
- `confidence`
- `x1`
- `y1`
- `x2`
- `y2`

### Frontend

1. pintar la imagen usando `live.jpg`
2. llamar a `/latest`
3. dibujar encima:
   - contador
   - temperatura
   - humedad
   - cajas

## Opcion 2. Integracion mas limpia

La recomendable para proyecto final.

### Backend

El backend de vuestros compañeros hace de intermediario:

1. consume la API de `V2ChincheMalva`
2. guarda datos en vuestra base de datos
3. expone sus propios endpoints al frontend

Ventajas:

- el frontend no depende directamente de mi API
- toda la logica de negocio queda centralizada
- podéis cachear, filtrar o transformar datos

## Frecuencias recomendadas

### Para `/latest`

- backend: cada `2` o `5` segundos
- frontend: cada `0.2` a `1` segundo según necesidad

### Para `/events`

- bajo demanda
- o cada `30` / `60` segundos si queréis sincronizar histórico

### Para `/stats`

- bajo demanda
- o cada `10` / `30` segundos si hay dashboard

### Para `live.jpg`

- frontend: refresco visual según necesidad

## Ejemplos rapidos

## Ejemplo en JavaScript para frontend

```js
async function cargarEstado() {
  const res = await fetch("https://chinches.caserita-j.es/latest");
  const data = await res.json();
  console.log(data.total_detections);
  console.log(data.temperature_c);
  console.log(data.humidity_pct);
  console.log(data.boxes);
}
```

### Ejemplo de imagen viva

```js
const img = document.getElementById("camara");
setInterval(() => {
  img.src = `https://chinches.caserita-j.es/live.jpg?t=${Date.now()}`;
}, 200);
```

### Ejemplo en Java con Spring

```java
String url = "https://chinches.caserita-j.es/latest";
RestTemplate restTemplate = new RestTemplate();
Map<String, Object> data = restTemplate.getForObject(url, Map.class);
System.out.println(data.get("total_detections"));
```

## Estructura de base de datos recomendada

### Tabla principal de lecturas

Campos recomendados:

- `id`
- `camera_id`
- `timestamp`
- `model`
- `total_detections`
- `temperature_c`
- `humidity_pct`
- `image_width`
- `image_height`
- `created_at`

### Tabla de cajas detectadas

Campos recomendados:

- `id`
- `reading_id`
- `box_index`
- `label`
- `confidence`
- `x1`
- `y1`
- `x2`
- `y2`

Relación:

- una lectura puede tener muchas cajas

## Notas importantes

### 1. Las cajas ya vienen calculadas

No hace falta volver a detectar nada en vuestro backend.

La API ya devuelve:

- el total
- las cajas
- la temperatura
- la humedad

### 2. Las coordenadas de cajas están en píxeles

Ahora mismo:

- `x1`, `y1`, `x2`, `y2`

ya salen preparadas para dibujar sobre una imagen de:

- `image_width`
- `image_height`

### 3. Si vais a dibujar cajas en frontend

Usad siempre:

- `image_width`
- `image_height`

para escalar bien al tamaño real del contenedor.

### 4. Si la API no responde

Primero probad:

```text
https://chinches.caserita-j.es/health
```

Si `health` responde, el servicio está vivo.

## Flujo recomendado del equipo

1. El frontend muestra `live.jpg`
2. El frontend o backend llama a `/latest`
3. El backend guarda histórico en vuestra BD
4. El frontend consulta vuestro backend para dashboard, tablas y gráficas

## Resumen corto

Si queréis integrarlo rápido:

- imagen: `https://chinches.caserita-j.es/live.jpg`
- estado actual: `https://chinches.caserita-j.es/latest`
- histórico: `https://chinches.caserita-j.es/events`
- estadísticas: `https://chinches.caserita-j.es/stats`
- salud: `https://chinches.caserita-j.es/health`

Con eso ya podéis:

- mostrar la cámara
- mostrar el número de chinches
- dibujar cajas
- guardar datos en base de datos
- montar el dashboard en frontend
