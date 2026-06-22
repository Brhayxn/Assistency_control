# archivo: api/routes/personas.py
# importa de: services/registro.py, state.py, core/face_engine.py
# importado por: api/__init__.py
"""
Rutas para registro de personas.
"""
import cv2
import base64
import numpy as np
from flask import Blueprint, request, jsonify
from services.registro import registrar_persona, obtener_personas
import state
from state import lock_frame


bp = Blueprint("personas", __name__)


@bp.route("/api/registrar", methods=["POST"])
def api_registrar():
    datos_req         = request.get_json()
    nombre            = datos_req.get("nombre", "").strip()
    usar_frame_actual = datos_req.get("usar_frame_actual", False)
    foto_b64          = datos_req.get("foto", "")

    if not nombre:
        return jsonify({"ok": False, "error": "Nombre invalido"})

    if usar_frame_actual:
        with lock_frame:
            frame = state.ultimo_frame.copy() if state.ultimo_frame is not None else None
        if frame is None:
            return jsonify({"ok": False, "error": "Sin senal de camara"})
        img = frame
    else:
        if not foto_b64:
            return jsonify({"ok": False, "error": "Sin imagen"})
        _, encoded = foto_b64.split(",", 1)
        img_bytes  = base64.b64decode(encoded)
        np_arr     = np.frombuffer(img_bytes, np.uint8)
        img        = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    ok, msg = registrar_persona(nombre, img)
    if ok:
        import os
        os.makedirs("datos/personas", exist_ok=True)
        cv2.imwrite(f"datos/personas/{nombre}.jpg", img)

    return jsonify({"ok": ok, "mensaje": msg})


@bp.route("/api/personas")
def api_personas():
    nombres = obtener_personas()
    return jsonify({"nombres": nombres, "total": len(nombres)})
