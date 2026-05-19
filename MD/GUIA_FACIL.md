# Guia Facil V2 ChincheMalva

Esta guia esta escrita para entender la `v2` sin hablar raro.

## Que hace esta carpeta

Esta carpeta sirve para:

- arrancar la camara IMX500
- cargar el modelo `v2` de chinche malva
- dibujar cajas encima de cada chinche
- poner el numero total abajo a la izquierda
- poner temperatura y humedad arriba a la derecha

## Mapa rapido

```mermaid
flowchart TD
    A[Tu haces doble clic en un lanzador] --> B[Lanzador]
    B --> C[Runtime]
    C --> D[Modelo v2 en la IMX500]
    D --> E[La camara empieza a mirar]
    E --> F[Se dibujan cajas y numeros]
    E --> G[Se lee temp y humedad del sensor]
    F --> H[Lo ves en pantalla]
    G --> H
```

## Donde esta cada cosa

- `Lanzadores/`: los botones de arranque
- `Modelo/`: el cerebro ya exportado para la camara
- `Runtime/`: el guion que junta todo
- `Sensor/`: el ejemplo del sensor de temperatura y humedad
- `logs/`: logs de los lanzadores visuales y seguros
- `data/`: estado, snapshots, histórico y logs de la API

## Que lanzador usar

- `V2_Visual_Sensible.desktop`
  Es el mejor para probar ahora mismo porque detecta mas facil.

- `V2_Seguro.desktop`
  Es para dejarlo estable y sin ventana.

- `V2_Visual.sh`
  Es el lanzador base visual.

- `V2_Visual_Intermedio.sh`, `V2_Visual_Equilibrado.sh`, `V2_Visual_Preciso.sh`
  Son variantes con filtros mas duros o mas blandos.

## Paso a paso para usarlo

1. Enciende la Raspberry.
2. Conecta la IMX500.
3. Deja la luz mas o menos estable.
4. Abre `V2_Visual_Sensible.desktop`.
5. Espera a que salga la ventana.
6. Mira las cajas encima de las chinches.
7. Abajo a la izquierda veras el total.
8. Arriba a la derecha veras temperatura y humedad.

## Como leer la pantalla

- Cada caja marca una chinche detectada.
- El numerito dentro de la caja es su numero en ese frame.
- Abajo a la izquierda pone `Chinches malvas: N`.
- Si hay `5` o menos, el total sale en amarillo.
- Si hay mas de `5`, el total sale en rojo.
- Arriba a la derecha sale la temperatura y la humedad.

## Si no detecta bien

Prueba en este orden:

1. `V2_Visual_Sensible.desktop`
2. `V2_Visual_Intermedio.sh`
3. `V2_Visual_Equilibrado.sh`
4. `V2_Visual_Preciso.sh`

Regla facil:

- `Sensible` detecta mas, pero puede inventarse alguna.
- `Preciso` inventa menos, pero puede perder chinches reales.

## Si falla y se cierra

Mira:

- `logs/imx500_launch_visual.log`
- `logs/imx500_launch_safe.log`
- `data/logs/runtime.log`
- `data/logs/api.log`

Los fallos mas normales suelen ser estos:

- la camara ya esta ocupada por otra prueba
- la ventana grafica no ha arrancado bien
- falta el modelo o las etiquetas
- el sensor de temperatura no responde en ese momento

## Dependencias que siguen fuera de esta carpeta

Aunque aqui esta todo lo importante de la `v2`, hay dos cosas del sistema que siguen fuera:

- `PYTHON_IMX` en `config/runtime.env`
  Aqui apuntas al Python que mueve la IMX500 y OpenCV.

- `SENSOR_PYTHON` en `config/runtime.env`
  Aqui apuntas al Python con las librerias del DHT22.

Dicho de forma simple: la carpeta trae la receta y los ingredientes del proyecto, pero la cocina sigue siendo la Raspberry.
