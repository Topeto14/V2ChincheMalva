# Chuleta Rapida De Integracion

## URL base

```text
https://chinches.caserita-j.es
```

## Endpoints que vais a usar

### Estado actual

```text
GET https://chinches.caserita-j.es/latest
```

Devuelve:

- número de chinches detectadas
- temperatura
- humedad
- cajas detectadas

### Histórico

```text
GET https://chinches.caserita-j.es/events
```

Con filtros:

```text
GET https://chinches.caserita-j.es/events?limit=50
GET https://chinches.caserita-j.es/events?limit=200&date_from=2026-05-12T00:00:00&date_to=2026-05-12T23:59:59
```

### Estadísticas

```text
GET https://chinches.caserita-j.es/stats
```

### Salud

```text
GET https://chinches.caserita-j.es/health
```

### Imagen viva

```text
GET https://chinches.caserita-j.es/live.jpg
```

## Para frontend

Usad:

- `live.jpg` para la imagen
- `/latest` para:
  - contador
  - temperatura
  - humedad
  - cajas

### Ejemplo rápido

```js
async function cargarEstado() {
  const res = await fetch("https://chinches.caserita-j.es/latest");
  const data = await res.json();
  console.log(data.total_detections);
  console.log(data.boxes);
}

setInterval(() => {
  document.getElementById("camara").src =
    `https://chinches.caserita-j.es/live.jpg?t=${Date.now()}`;
}, 200);
```

## Para backend

Usad:

- `/latest` para guardar el estado actual
- `/events` para histórico
- `/stats` para gráficas o resúmenes

### Ejemplo rápido en Spring

```java
String url = "https://chinches.caserita-j.es/latest";
RestTemplate restTemplate = new RestTemplate();
Map<String, Object> data = restTemplate.getForObject(url, Map.class);
System.out.println(data.get("total_detections"));
```

## Campos importantes de `/latest`

- `camera_id`
- `timestamp`
- `model`
- `total_detections`
- `temperature_c`
- `humidity_pct`
- `image_width`
- `image_height`
- `boxes`

## Campos importantes de cada caja

- `id`
- `label`
- `confidence`
- `x1`
- `y1`
- `x2`
- `y2`

## Base de datos recomendada

### Tabla de lecturas

- `camera_id`
- `timestamp`
- `model`
- `total_detections`
- `temperature_c`
- `humidity_pct`
- `image_width`
- `image_height`

### Tabla de cajas

- `reading_id`
- `box_index`
- `label`
- `confidence`
- `x1`
- `y1`
- `x2`
- `y2`

## Frecuencias recomendadas

- frontend imagen: cada `200 ms`
- frontend `/latest`: cada `0.2` a `1` segundo
- backend `/latest`: cada `2` a `5` segundos
- `/events` y `/stats`: bajo demanda o cada `30` a `60` segundos

## Si algo falla

Primero probad:

```text
https://chinches.caserita-j.es/health
```

## Resumen corto

Si queréis integrarlo ya:

- imagen: `https://chinches.caserita-j.es/live.jpg`
- datos actuales: `https://chinches.caserita-j.es/latest`
- histórico: `https://chinches.caserita-j.es/events`
- estadísticas: `https://chinches.caserita-j.es/stats`
