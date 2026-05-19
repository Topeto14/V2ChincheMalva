import time
import board
import adafruit_dht
import csv
import os
from datetime import datetime

# Configuración del sensor
dhtDevice = adafruit_dht.DHT22(board.D4)
archivo_datos = "datos_sensor.csv"

print(f"Iniciando registro en {archivo_datos}...")
print("Presiona Ctrl+C para detener")

# Crear el archivo con encabezados si no existe
if not os.path.exists(archivo_datos):
    with open(archivo_datos, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(["Fecha", "Hora", "Temperatura_C", "Humedad_Perc"])

while True:
    try:
        # Obtener lectura
        temp = dhtDevice.temperature
        hum = dhtDevice.humidity
        
        if temp is not None and hum is not None:
            ahora = datetime.now()
            fecha = ahora.strftime("%Y-%m-%d")
            hora = ahora.strftime("%H:%M:%S")
            
            # Mostrar en pantalla
            print(f"[{hora}] Temp: {temp:.1f}°C | Hum: {hum}%")
            
            # Guardar en el CSV (modo 'a' de append/añadir)
            with open(archivo_datos, mode='a', newline='') as file:
                writer = csv.writer(file)
                writer.writerow([fecha, hora, temp, hum])
        
    except RuntimeError as error:
        # Errores de lectura ocasionales del DHT
        print(f"Error: {error.args[0]}")
        time.sleep(2.0)
        continue
    except Exception as error:
        dhtDevice.exit()
        raise error

    # Esperar 10 segundos para la siguiente lectura (ajustable)
    time.sleep(10.0)
