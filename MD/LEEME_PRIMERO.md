# V2 ChincheMalva

Esta carpeta es el paquete de trabajo de la version `v2` para la IMX500.

Si quieres ir rapido:

1. Abre `Lanzadores/V2_Visual_Sensible.desktop` si quieres ver la camara con cajas.
2. Abre `Lanzadores/V2_Seguro.desktop` si quieres la version estable sin ventana.
3. Si algo falla, mira `logs/` y `data/logs/`.

Lo importante que hay dentro:

- `config/runtime.env`: configuracion central para rutas, puertos y parametros.
- `Modelo/`: el modelo exportado a IMX500.
- `Runtime/`: el motor que carga la camara, pinta cajas y lee temperatura/humedad.
- `Lanzadores/`: los accesos para abrir la `v2`.
- `Sensor/`: referencia del script del DHT22.
- `logs/`: logs de los lanzadores visual/seguro.
- `data/logs/`: logs del runtime y de la API cuando usas `Lanzar_V2_Camara_API.sh`.

Guias:

- [README.md](../README.md)
- [GUIA_FACIL.md](./GUIA_FACIL.md)
- [GUIA_TECNICA.md](./GUIA_TECNICA.md)
- [GUIA_API_V2.md](./GUIA_API_V2.md)
- [DESPLIEGUE_FINAL_V2_CHINCHE_MALVA.md](./DESPLIEGUE_FINAL_V2_CHINCHE_MALVA.md)
