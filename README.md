# Evaluacion2 — Geolocalización con Python (GraphHopper)

Script en Python que calcula rutas y muestra 
**instrucciones paso a paso en español**, con **distancia** y **tiempo** 
formateados a **2 decimales**. 
Permite **salir** escribiendo `s` o `salir`
y el tiempo se imprime en **min**, **horas decimales** y **HH:MM**.

## Requisitos
- Python 3
- `requests` (`pip install requests`)
- Token de GraphHopper (reemplaza `TU_API_KEY_AQUI` dentro del archivo `rutas_grapphopper.py`).

## Cómo ejecutar
```bash
pip install requests
python3 rutas_grapphopper.py
