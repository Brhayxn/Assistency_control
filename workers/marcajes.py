# archivo: workers/marcajes.py
# importa de: state.py, services/marcaje.py, api/sse.py
# importado por: main.py
"""
Hilo 3: Marcaje en DB. Unico responsable de escribir en la tabla asistencia.
"""
import time
from queue import Empty
from datetime import datetime
import state
from services.marcaje import marcar_persona
from api.sse import broadcast_marcaje

COOLDOWN_AVISO = 3

def loop_marcajes():
    print("[marcajes] Hilo de marcaje iniciado")
    ultimo_aviso = {}

    while True:
        try:
            item   = state.cola_marcajes.get(timeout=5)
            nombre = item["nombre"]
            ahora  = item["timestamp"]

            puede, recien, ya_estaba = marcar_persona(nombre, ahora)

            if not puede:
                continue

            if recien:
                print(f"[marcajes] ✓ {nombre} — {datetime.now().strftime('%H:%M:%S')}")

            ultimo_av   = ultimo_aviso.get(nombre, 0)
            debe_avisar = recien or (ya_estaba and (ahora - ultimo_av) > COOLDOWN_AVISO)

            if debe_avisar:
                ultimo_aviso[nombre] = ahora
                broadcast_marcaje({
                    "nombre":        nombre,
                    "ya_registrado": ya_estaba,
                    "confianza":     item.get("confianza", 0),
                    "timestamp":     ahora,
                    "recien":        recien,
                })

        except Empty:
            continue
        except Exception as e:
            print(f"[marcajes] ERROR: {e}")
            time.sleep(0.5)