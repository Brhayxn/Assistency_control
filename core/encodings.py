# archivo: core/encodings.py
# importa de: cache/encodings.py
# importado por: workers/reconocimiento.py, services/registro.py
"""
Funciones de comparacion de embeddings.
"""
import numpy as np
from cache.encodings import cargar_encodings
from config import UMBRAL


def similitud_coseno(a: np.ndarray, b: np.ndarray) -> float:
    a = a / (np.linalg.norm(a) + 1e-6)
    b = b / (np.linalg.norm(b) + 1e-6)
    return float(1.0 - np.dot(a, b))


def mejor_coincidencia(embedding: np.ndarray, datos: dict):
    if not datos["nombres"]:
        return None, 999.0
    distancias = [similitud_coseno(embedding, enc) for enc in datos["encodings"]]
    idx = int(np.argmin(distancias))
    return datos["nombres"][idx], distancias[idx]
