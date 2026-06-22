# archivo: services/registro.py
# importa de: core/face_engine.py, cache/encodings.py, db/repositories/personas.py
# importado por: api/routes/personas.py
"""
Servicio de registro de nuevas personas al sistema.
"""
import cv2
from core.face_engine import detectar_rostros
from cache.encodings import cargar_encodings, guardar_encodings, invalidar_cache_encodings
from db.repositories.personas import registrar as registrar_persona_db


def registrar_persona(nombre: str, img):
    rostros = detectar_rostros(img)
    if not rostros:
        return False, "No se detecto ningun rostro. Mejora la iluminacion."
    if len(rostros) > 1:
        return False, f"Se detectaron {len(rostros)} rostros. Debe estar solo."
    embedding = rostros[0]["embedding"]
    datos = cargar_encodings()
    if nombre in datos["nombres"]:
        idx = datos["nombres"].index(nombre)
        datos["encodings"][idx] = embedding
    else:
        datos["nombres"].append(nombre)
        datos["encodings"].append(embedding)
    guardar_encodings(datos)
    invalidar_cache_encodings()
    registrar_persona_db(nombre)
    return True, f"{nombre} registrado correctamente"


def obtener_personas():
    datos = cargar_encodings()
    return datos["nombres"]
