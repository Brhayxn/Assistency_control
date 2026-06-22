# archivo: workers/reconocimiento.py
# importa de: state.py, config.py, core/face_engine.py, core/encodings.py, cache/encodings.py
# importado por: main.py
"""
Hilo 2: Reconocimiento de rostros. Solo detecta y encola nombres — NUNCA escribe en DB.
"""
import cv2
import time
from queue import Empty
from datetime import datetime
import state                                          # ← módulo completo
from state import cola_frames, cola_marcajes          # ← queues ok, no se reasignan
from config import SKIP_ACTIVO, SKIP_PARCIAL, SKIP_IDLE, UMBRAL
from core.face_engine import get_face_app, detectar_rostros
from core.encodings import mejor_coincidencia
from cache.encodings import cargar_encodings


def loop_reconocimiento():
    get_face_app()

    frame_count = 0
    intervalo   = SKIP_IDLE

    while True:
        try:
            frame = cola_frames.get(timeout=1)
        except Empty:
            continue

        frame_count += 1
        if frame_count % intervalo != 0:
            continue

        with state.lock_modo:                         # ← via módulo
            pausado = state.modo_pausa                # ← via módulo

        if pausado:
            continue

        datos = cargar_encodings()
        if not datos["nombres"]:
            intervalo = SKIP_IDLE
            continue

        anotado      = frame.copy()
        ahora        = time.time()
        hay_conocido = False

        rostros = detectar_rostros(frame)

        for r in rostros:
            x1, y1, x2, y2       = r["bbox"]
            nombre_enc, distancia = mejor_coincidencia(r["embedding"], datos)

            if nombre_enc and distancia < UMBRAL:
                confianza    = 1.0 - distancia
                hay_conocido = True
                cola_marcajes.put({
                    "nombre":    nombre_enc,
                    "confianza": int(confianza * 100),
                    "timestamp": ahora,
                })
                color = (0, 220, 0)
                label = f"{nombre_enc} {int(confianza*100)}%"
            else:
                color = (0, 0, 220)
                label = "Desconocido"

            cv2.rectangle(anotado, (x1, y1), (x2, y2), color, 2)
            cv2.rectangle(anotado, (x1, y2), (x2, y2+28), color, cv2.FILLED)
            cv2.putText(anotado, label, (x1+4, y2+20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

        intervalo = SKIP_ACTIVO if hay_conocido else (SKIP_PARCIAL if rostros else SKIP_IDLE)

        hora_str = datetime.now().strftime("%H:%M:%S")
        cv2.putText(anotado, hora_str, (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        if pausado:
            cv2.putText(anotado, "MODO REGISTRO", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)

        with state.lock_frame:                        # ← via módulo
            state.frame_anotado = anotado             # ← actualiza state real


