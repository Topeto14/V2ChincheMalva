# Memoria TFG V2 ChincheMalva

## Titulo propuesto

Sistema de deteccion de chinche malva con camara IMX500, exposicion web segura e integracion por API.

## Resumen

Este proyecto construye una solucion completa para detectar chinche malva en tiempo real usando una Raspberry Pi con camara IMX500 y un sensor ambiental de temperatura y humedad. La deteccion se publica por una API propia y por una interfaz web accesible desde Internet a traves de una VPS.

La arquitectura se ha diseñado para no depender del frontend ni del backend de otros compañeros. El sistema funciona de forma autonoma y ofrece:

- vision en directo
- conteo de detecciones
- temperatura y humedad ambiente
- historico de eventos
- API para integracion con terceros

## Objetivo

El objetivo es desplegar un sistema que:

1. detecte chinches malvas en tiempo real
2. exponga las detecciones y metadatos por HTTP/HTTPS
3. permita ver la camara desde fuera de la red local
4. almacene historico para consultas posteriores
5. sea reutilizable por otras aplicaciones sin modificar su codigo

## Problema que resuelve

El principal problema era que la deteccion se ejecutaba localmente en la Raspberry, pero no existia una forma limpia de:

- acceder al stream desde fuera
- consultar metadatos en formato consumible
- mantener historico
- ofrecer una interfaz web simple de demostracion

## Arquitectura final

```mermaid
flowchart LR
    A[Raspberry Pi 5] --> B[IMX500 + modelo v2]
    A --> C[Sensor DHT22]
    B --> D[Runtime Python]
    C --> D
    D --> E[FastAPI local]
    D --> F[JSON + Snapshot + SQLite + frame compartido]
    E --> G[Tailscale]
    G --> H[VPS Hostinger Ubuntu]
    H --> I[Nginx + HTTPS]
    I --> J[https://chinches.caserita-j.es]
```

## Tecnologias usadas

### En Raspberry

- Python
- IMX500
- FastAPI
- Uvicorn
- SQLite
- systemd
- Tailscale

### En VPS

- Ubuntu 24.04 LTS
- Nginx
- Certbot
- Let's Encrypt
- Tailscale

## Decision tecnica importante

La inferencia no se ha movido a la VPS porque la IMX500 esta fisicamente conectada a la Raspberry. Por eso se separan dos responsabilidades:

- Raspberry:
  adquisicion, inferencia, lectura de sensor y API local

- VPS:
  publicacion segura, proxy y acceso desde Internet

Esta separacion simplifica el despliegue y evita forzar una arquitectura incorrecta.

## Flujo del sistema

1. La camara IMX500 captura imagen.
2. El runtime ejecuta la inferencia del modelo `chinche_malva_v2`.
3. Se lee temperatura y humedad desde el DHT22.
4. Se genera:
   - ultimo estado en JSON
   - ultimo snapshot JPG
   - historico en JSONL
   - historico estructurado en SQLite
   - ultimo frame compartido en memoria para la web
5. FastAPI expone los datos localmente en `:8090`.
6. Tailscale conecta Raspberry y VPS.
7. Nginx publica el sistema en `https://chinches.caserita-j.es`.

## Endpoints expuestos

- `/`
  Panel web principal.

- `/health`
  Estado del servicio.

- `/latest`
  Ultimo estado detectado.

- `/events`
  Historico resumido.

- `/stats`
  Historico preparado para analitica.

- `/live.jpg`
  Imagen viva principal para frontend.

- `/snapshot.jpg`
  Ultima imagen disponible.

- `/stream.mjpg`
  Stream multipart MJPEG.

## Por que el stream se congelaba en la web

Durante las pruebas se observo que el stream MJPEG podia quedarse fijado en un frame al pasar por navegador, proxy y HTTPS.

La causa mas probable era la combinacion de:

- stream multipart
- comportamiento del navegador
- proxy inverso
- buffering o manejo de conexiones largas

### Solucion aplicada

La portada web no depende ya de `stream.mjpg` para la visualizacion principal.

En su lugar:

- usa `live.jpg`
- lo genera al vuelo desde el frame compartido
- separa la imagen rápida de la analítica y del histórico
- sincroniza la caja detectada con `/latest`

Eso da una vista casi en tiempo real mucho mas fiable para demo y presentacion.

El endpoint `stream.mjpg` se mantiene disponible para integracion externa.

## Persistencia de datos

El sistema guarda datos en dos formatos:

### JSONL

Ventajas:

- muy simple
- facil de leer
- sirve como respaldo

### SQLite

Ventajas:

- consultas mas limpias
- filtrado por fechas
- soporte para graficas e historico

La API usa SQLite como fuente principal si esta disponible.

## Seguridad actual

Actualmente el sistema tiene:

- acceso publico por HTTPS
- certificado Let's Encrypt
- publicacion a traves de VPS
- conectividad privada Raspberry-VPS mediante Tailscale

No se ha activado aun autenticacion en la API porque se ha priorizado la demo y la integracion.

## Despliegue

### Raspberry

- servicio `systemd`:
  `v2-chinchemalva-api`

### VPS

- `nginx`
- `certbot`
- subdominio `chinches.caserita-j.es`

## Resultado final

El proyecto consigue:

- deteccion funcional en tiempo real
- publicacion web externa
- API lista para integracion
- historico local
- despliegue estable al reiniciar
- caja visible y sincronizada en la portada

## Mejoras futuras

1. autenticacion por token
2. snapshots por evento
3. notificaciones por umbral
4. exportacion CSV/JSON por rango de fechas
5. panel frontend mas avanzado
6. integracion directa con el backend principal del resto del equipo

## Como defenderlo en la presentacion

### Idea fuerza

No es solo una deteccion local. Es una solucion completa desplegada:

- hardware
- inferencia
- sensorizacion
- API
- historico
- web publica
- VPS

### Puntos que venden bien

1. separacion correcta entre edge y servidor
2. publicacion segura por HTTPS
3. independencia respecto al resto del proyecto
4. integracion futura sencilla via API
5. persistencia real de datos con SQLite

## Frase corta de defensa

Se ha desarrollado un sistema edge-to-cloud en el que la Raspberry realiza la inferencia con IMX500 y la VPS expone el resultado al exterior mediante HTTPS, manteniendo tanto visualizacion en directo como historico explotable por API.
