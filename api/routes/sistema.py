# archivo: api/routes/sistema.py
# importa de: state.py, services/registro.py, services/reporte.py, api/sse.py
# importado por: api/__init__.py
"""
Rutas para control del sistema y estado.
"""
from flask import Blueprint, request, jsonify, render_template_string
import state
from state import lock_modo, lock_frame, cola_marcajes
from services.registro import obtener_personas
from services.reporte import obtener_reportes
from api.sse import _sse_clientes


bp = Blueprint("sistema", __name__)


@bp.route("/api/pausa", methods=["POST"])
def api_pausa():
    datos = request.get_json()
    with lock_modo:
        state.modo_pausa = datos.get("pausar", False)
    estado = "pausado" if state.modo_pausa else "activo"
    print(f"[modo] Marcaje {estado}")
    return jsonify({"ok": True, "modo": estado})


@bp.route("/api/estado")
def api_estado():
    with lock_modo:
        pausado = state.modo_pausa
    with lock_frame:
        tiene_camara = state.ultimo_frame is not None
    personas = obtener_personas()
    return jsonify({
        "camara_ok":     tiene_camara,
        "marcaje":       "pausado" if pausado else "activo",
        "personas":      len(personas),
        "clientes_sse":  len(_sse_clientes),
        "cola_marcajes": cola_marcajes.qsize(),
    })


@bp.route("/")
def index():
    return render_template_string("Hola")
