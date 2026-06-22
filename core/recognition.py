# archivo: core/recognition.py
# importa de: core/face_engine.py, core/encodings.py, cache/encodings.py, config.py
# importado por: workers/reconocimiento.py
"""
Logica de reconocimiento de rostros.
"""
import numpy as np
from core.face_engine import detectar_rostros
from core.encodings import mejor_coincidencia
from cache.encodings import cargar_encodings
from config import UMBRAL


def reconocer_rostros(frame):
    datos = cargar_encodings()
    if not datos["nombres"]:
        return [], datos

    rostros = detectar_rostros(frame)
    resultados = []

    for r in rostros:
        nombre_enc, distancia = mejor_coincidencia(r["embedding"], datos)
        confianza = 0
        if nombre_enc and distancia < UMBRAL:
            confianza = 1.0 - distancia
        resultados.append({
            "rostro": r,
            "nombre": nombre_enc,
            "distancia": distancia,
            "confianza": confianza,
        })

    return resultados, datos
