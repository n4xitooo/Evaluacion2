import sys
import re
import requests

# Tu API Key (explícita a petición tuya)
API_KEY = "TU-API-KEY-AQUI"

BASE_ROUTE = "https://graphhopper.com/api/1/route"
BASE_GEOCODE = "https://graphhopper.com/api/1/geocode"
HEADERS = {"Accept-Language": "es"}  # refuerza localización en español

def leer(msj: str) -> str:
    try:
        return input(msj).strip()
    except (EOFError, KeyboardInterrupt):
        print("\nSaliendo... ¡Hasta luego!")
        sys.exit(0)

def es_salida(txt: str) -> bool:
    return txt.lower() in ("s", "salir")

def km(metros: float) -> str:
    return f"{metros/1000:.2f} km"

def minutos(ms: float) -> str:
    return f"{ms/60000:.2f} min"

def horas(ms: float) -> str:
    return f"{ms/3600000:.2f} h"

def hhmm(ms: float) -> str:
    """Convierte ms a 'H:MM h' redondeando al minuto más cercano."""
    total_min = int(round(ms / 60000.0))
    h = total_min // 60
    m = total_min % 60
    return f"{h}:{m:02d} h"

def formato_tiempo(ms: float) -> str:
    """Ej.: '12.50 min (0.21 h | 0:13 h)'"""
    return f"{minutos(ms)} ({horas(ms)} | {hhmm(ms)})"

# --- Normalizador/Traductor de instrucciones ---
_REEMPLAZOS = [
    (r"\bDrive toward\b", "Conduce hacia"),
    (r"\bDrive to\b", "Conduce hasta"),
    (r"\bHead\b", "Dirígete"),
    (r"\bContinue straight\b", "Sigue recto"),
    (r"\bContinue onto\b", "Continúa por"),
    (r"\bContinue on\b", "Continúa por"),
    (r"\bContinue\b", "Continúa"),
    (r"\bTurn left\b", "Gira a la izquierda"),
    (r"\bTurn right\b", "Gira a la derecha"),
    (r"\bSlight left\b", "Gira levemente a la izquierda"),
    (r"\bSlight right\b", "Gira levemente a la derecha"),
    (r"\bKeep left\b", "Mantente a la izquierda"),
    (r"\bKeep right\b", "Mantente a la derecha"),
    (r"\bU-turn\b", "Retorno"),
    (r"\bAt the roundabout\b", "En la rotonda"),
    (r"\bTake the\b", "Toma"),
    (r"\bramp\b", "ramal"),
    (r"\bexit\b", "salida"),
    (r"\btoward\b", "hacia"),
    (r"\bDestination will be on the left\b", "El destino estará a la izquierda"),
    (r"\bDestination will be on the right\b", "El destino estará a la derecha"),
]

def traducir_instruccion(texto: str) -> str:
    t = texto or ""
    for pattern, repl in _REEMPLAZOS:
        t = re.sub(pattern, repl, t, flags=re.IGNORECASE)
    # compactar espacios y capitalizar
    t = re.sub(r"\s{2,}", " ", t).strip()
    if t:
        t = t[0].upper() + t[1:]
    return t

def intentar_coord(entrada: str):
    try:
        partes = [p.strip() for p in entrada.split(",")]
        if len(partes) != 2:
            return None
        lat, lon = float(partes[0]), float(partes[1])
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return lat, lon
    except Exception:
        return None
    return None

def geocodificar(query: str):
    params = {"q": query, "limit": 1, "locale": "es", "key": API_KEY}
    r = requests.get(BASE_GEOCODE, params=params, headers=HEADERS, timeout=15)
    r.raise_for_status()
    js = r.json()
    if not js.get("hits"):
        raise ValueError(f"No se encontró la ubicación: {query}")
    hit = js["hits"][0]
    lat = hit["point"]["lat"]
    lon = hit["point"]["lng"]
    nombre = hit.get("name", query)
    ciudad = hit.get("city")
    estado = hit.get("state")
    pais = hit.get("country")
    extras = ", ".join([x for x in [ciudad, estado, pais] if x])
    if extras:
        nombre = f"{nombre} ({extras})"
    return lat, lon, nombre

def pedir_punto(etiqueta: str):
    while True:
        s = leer(f"Ingrese {etiqueta} (dirección o lat,lon) o 's' para salir: ")
        if es_salida(s):
            print("Saliendo... ¡Hasta luego!")
            sys.exit(0)
        coords = intentar_coord(s)
        if coords:
            lat, lon = coords
            return lat, lon, f"{lat:.6f},{lon:.6f}"
        try:
            lat, lon, nombre = geocodificar(s)
            return lat, lon, nombre
        except requests.HTTPError as e:
            print(f"❌ Error HTTP al geocodificar: {e}. Intente nuevamente.")
        except Exception as e:
            print(f"⚠️ {e}. Intente nuevamente.")

def solicitar_ruta(origen, destino, profile="car"):
    """
    profile: 'car' | 'bike' | 'foot'
    IMPORTANTE: calc_points=True para que lleguen instrucciones.
    """
    params = {
        "profile": profile,
        "point": [f"{origen[0]},{origen[1]}", f"{destino[0]},{destino[1]}"],
        "locale": "es",
        "points_encoded": "false",
        "instructions": "true",
        "calc_points": "true",   # necesario para recibir instrucciones
        "key": API_KEY
    }
    r = requests.get(BASE_ROUTE, params=params, headers=HEADERS, timeout=25)
    r.raise_for_status()
    data = r.json()
    if "paths" not in data or not data["paths"]:
        raise RuntimeError("No se obtuvo una ruta desde la API.")
    return data["paths"][0]

def elegir_modo():
    while True:
        modo = leer("Modo de viaje [auto/bici/pie] (Enter = auto): ").lower()
        if es_salida(modo):
            print("Saliendo... ¡Hasta luego!")
            sys.exit(0)
        if modo in ("", "auto"):
            return "car", "Auto"
        if modo in ("bici", "bicicleta"):
            return "bike", "Bicicleta"
        if modo in ("pie", "caminar", "a pie"):
            return "foot", "A pie"
        print("Opción no válida. Escriba auto, bici o pie (o 's' para salir).")

def main():
    if not API_KEY or len(API_KEY) < 10:
        print("⚠️ Falta configurar el token de GraphHopper (API_KEY).")
        sys.exit(1)

    print("🧭 Planificador de Rutas — GraphHopper (Español)")
    print("Escriba coordenadas como 'lat,lon' (ej: -33.45,-70.66) o una dirección textual.")
    print("Puede salir en cualquier momento escribiendo 's' o 'salir'.")

    profile, nombre_modo = elegir_modo()

    while True:
        lat_o, lon_o, nombre_o = pedir_punto("el ORIGEN")
        lat_d, lon_d, nombre_d = pedir_punto("el DESTINO")

        try:
            path = solicitar_ruta((lat_o, lon_o), (lat_d, lon_d), profile=profile)
        except requests.HTTPError as e:
            print(f"❌ Error HTTP ({e}). Revise su conexión o el estado del servicio.")
            continue
        except requests.RequestException as e:
            print(f"❌ Error de red: {e}.")
            continue
        except Exception as e:
            print(f"❌ Error al calcular la ruta: {e}")
            continue

        distancia_total = float(path.get("distance", 0.0))
        tiempo_total = float(path.get("time", 0.0))

        print("\n========== Resumen del viaje ==========")
        print(f"Modo: {nombre_modo}")
        print(f"Desde: {nombre_o}")
        print(f"Hasta: {nombre_d}")
        print(f"Distancia total: {km(distancia_total)}")
        print(f"Tiempo estimado: {formato_tiempo(tiempo_total)}")

        instrucciones = path.get("instructions")
        if isinstance(instrucciones, dict) and "instructions" in instrucciones:
            instrucciones = instrucciones["instructions"]

        if isinstance(instrucciones, list) and len(instrucciones) > 0:
            print("\n📜 Instrucciones paso a paso (narrativa en español):")
            for i, step in enumerate(instrucciones, start=1):
                original = (step.get("text") or "").strip()
                texto = traducir_instruccion(original)
                d_step = km(float(step.get("distance", 0.0)))
                t_ms = float(step.get("time", 0.0))
                print(f"{i:02d}. {texto} ({d_step}, {formato_tiempo(t_ms)})")
        else:
            print("\n⚠️ La API no envió instrucciones detalladas.")
            print("   Pruebe con otro modo (auto/bici/pie) o verifique los puntos origen/destino.")

        continuar = leer("\n¿Calcular otra ruta? (Enter = sí / 's' o 'salir' = terminar): ")
        if es_salida(continuar):
            print("¡Hasta luego!")
            break

if __name__ == "__main__":
    main()
