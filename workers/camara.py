# archivo: workers/camara.py
# importa de: state.py, config.py
# importado por: main.py
"""
Hilo 1: Captura de frames desde la camara.
"""
import cv2
import time
from queue import Empty
import state
from state import lock_frame, cola_frames
from config import CAMARA_URL


def loop_camara():
    print(f"[camara] Conectando a {CAMARA_URL}...")
    cam = cv2.VideoCapture(CAMARA_URL)

    if not cam.isOpened():
        print("[camara] ERROR: no se pudo abrir la camara")
        return

    print("[camara] Stream iniciado OK")

    while True:
        ret, frame = cam.read()
        if not ret:
            print("[camara] Sin senal, reintentando...")
            time.sleep(1)
            cam = cv2.VideoCapture(CAMARA_URL)
            continue

        with lock_frame:
            state.ultimo_frame  = frame
            state.frame_anotado = frame.copy()

        if cola_frames.full():
            try:
                cola_frames.get_nowait()
            except Empty:
                pass
        cola_frames.put(frame)
