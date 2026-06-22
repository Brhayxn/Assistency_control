# archivo: cache/encodings.py
# importa de: config.py
# importado por: core/encodings.py, services/registro.py
"""
Cache en RAM de los encodings de rostros.
"""
import os
import pickle
from config import ARCHIVO_ENC


_cache_encodings = {"nombres": [], "encodings": []}
_cache_mtime     = 0


def cargar_encodings() -> dict:
    global _cache_encodings, _cache_mtime
    if not os.path.exists(ARCHIVO_ENC):
        return {"nombres": [], "encodings": []}
    mtime = os.path.getmtime(ARCHIVO_ENC)
    if mtime != _cache_mtime:
        with open(ARCHIVO_ENC, "rb") as f:
            _cache_encodings = pickle.load(f)
        _cache_mtime = mtime
    return _cache_encodings


def guardar_encodings(datos: dict):
    os.makedirs("datos", exist_ok=True)
    with open(ARCHIVO_ENC, "wb") as f:
        pickle.dump(datos, f)


def invalidar_cache_encodings():
    global _cache_mtime
    _cache_mtime = 0
