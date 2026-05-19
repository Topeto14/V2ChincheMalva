# Arranque En Otro Sitio O Wi‑Fi

## Para qué sirve este documento

Esto explica cómo volver a poner en marcha `V2ChincheMalva` si:

- apagas la Raspberry
- apagas la cámara
- te llevas el montaje a otro sitio
- cambias a otra Wi‑Fi

La idea importante es esta:

- la detección corre en la Raspberry
- la publicación pública sale por la VPS
- para que todo vuelva a funcionar, la Raspberry tiene que arrancar bien, tener Internet y volver a conectar por `Tailscale`

## Qué tiene que haber físicamente

Antes de encender nada, revisa:

- Raspberry Pi
- cámara IMX500 conectada
- sensor DHT22 conectado
- alimentación de la Raspberry
- acceso a una Wi‑Fi con Internet

## Caso 1. Lo apago y lo vuelvo a encender en el mismo sitio

Este es el caso fácil.

### Qué debería pasar solo

Cuando la Raspberry arranca:

1. se conecta a la red
2. `tailscaled` arranca
3. `v2-chinchemalva-api.service` arranca
4. se levanta:
   - `run_imx500_yolo.py`
   - `uvicorn`
5. la VPS vuelve a poder ver la API

### Qué comprobar

En la Raspberry:

```bash
systemctl status v2-chinchemalva-api --no-pager
```

Y también:

```bash
systemctl status tailscaled --no-pager
```

Si todo está bien, deberías poder abrir:

```text
https://chinches.caserita-j.es/
```

## Caso 2. Lo llevo a otro sitio con otra Wi‑Fi

Aquí lo importante no es la cámara. Lo importante es que la Raspberry vuelva a tener Internet.

## Orden recomendado

1. Conecta la Raspberry y la cámara.
2. Enciende la Raspberry.
3. Conéctala a la nueva Wi‑Fi.
4. Espera a que tenga red.
5. Comprueba `Tailscale`.
6. Comprueba el servicio de `V2ChincheMalva`.
7. Prueba la web pública.

## Cómo conectar a la nueva Wi‑Fi

Depende de cómo la uses normalmente:

- escritorio de Raspberry
- `nmcli`
- o configuración previa guardada

Lo importante es que al final la Raspberry tenga salida a Internet.

## Qué comprobar en la Raspberry

### 1. Ver si tiene red

```bash
ip a
ping -c 3 8.8.8.8
```

### 2. Ver si Tailscale está conectado

```bash
tailscale status
tailscale ip -4
```

Lo normal es ver:

- una IP `100.x.x.x`
- la VPS también visible en `tailscale status`

### 3. Ver si el servicio de la cámara está activo

```bash
systemctl status v2-chinchemalva-api --no-pager
```

### 4. Ver logs si algo falla

```bash
journalctl -u v2-chinchemalva-api -f
```

## Si no arranca solo

Puedes levantarlo manualmente con:

```bash
sudo systemctl restart v2-chinchemalva-api
```

Y comprobar otra vez:

```bash
systemctl status v2-chinchemalva-api --no-pager
```

## Cómo saber si ya está todo bien

### En la Raspberry

Prueba en local:

```bash
curl http://127.0.0.1:8090/health
curl http://127.0.0.1:8090/latest
```

### Desde fuera

Prueba la pública:

```text
https://chinches.caserita-j.es/health
https://chinches.caserita-j.es/latest
https://chinches.caserita-j.es/
```

Si eso abre, el sistema ya volvió.

## Qué puede romperse al cambiar de sitio

### 1. No conecta a la nueva Wi‑Fi

Síntoma:

- no hay Internet
- no hay Tailscale
- la VPS no puede ver la Raspberry

Qué hacer:

- volver a conectar la Raspberry a la Wi‑Fi
- repetir `ping`
- repetir `tailscale status`

### 2. Tailscale no levanta

Síntoma:

- la Raspberry tiene Internet
- pero no aparece IP `100.x.x.x`

Qué hacer:

```bash
sudo systemctl restart tailscaled
tailscale status
```

Si hace falta:

```bash
sudo tailscale up
```

### 3. La cámara no arranca

Síntoma:

- el servicio arranca pero la IMX500 falla

Qué hacer:

- revisar conexión física de la cámara
- revisar logs:

```bash
journalctl -u v2-chinchemalva-api -f
```

### 4. La web pública no carga

Síntoma:

- en local funciona
- pero `https://chinches.caserita-j.es/` no

Qué hacer:

1. comprobar `tailscale status`
2. comprobar `v2-chinchemalva-api`
3. si la Raspberry está bien, revisar la VPS

## Comandos útiles de verdad

### Estado del servicio principal

```bash
systemctl status v2-chinchemalva-api --no-pager
```

### Reiniciar servicio principal

```bash
sudo systemctl restart v2-chinchemalva-api
```

### Ver logs del servicio principal

```bash
journalctl -u v2-chinchemalva-api -f
```

### Estado de Tailscale

```bash
systemctl status tailscaled --no-pager
tailscale status
tailscale ip -4
```

### Reiniciar Tailscale

```bash
sudo systemctl restart tailscaled
```

## Secuencia corta de recuperación

Si llegas a otro sitio y quieres ir al grano:

1. enciende Raspberry y cámara
2. conecta la Raspberry a la nueva Wi‑Fi
3. ejecuta:

```bash
tailscale status
systemctl status v2-chinchemalva-api --no-pager
```

4. si algo falla:

```bash
sudo systemctl restart tailscaled
sudo systemctl restart v2-chinchemalva-api
```

5. prueba:

```text
https://chinches.caserita-j.es/
```

## Resumen corto

Para que funcione en otro sitio necesitas solo tres cosas:

1. que la Raspberry arranque
2. que tenga Internet por la nueva Wi‑Fi
3. que `Tailscale` y `v2-chinchemalva-api` levanten bien

Si esas tres cosas pasan, la web pública vuelve a funcionar sin tener que rehacer la VPS.
