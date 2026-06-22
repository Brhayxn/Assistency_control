# archivo: api/routes/asistencia.py
# importa de: services/marcaje.py, services/reporte.py, cache/marcados.py
# importado por: api/__init__.py
"""
Rutas para gestion de asistencia y reportes.
"""
from flask import Blueprint, request, jsonify, send_file
from datetime import datetime
from services.marcaje import marcar_manual
from services.reporte import obtener_reportes, exportar_excel
from cache.marcados import invalidar_cache_marcados


bp = Blueprint("asistencia", __name__)


@bp.route("/api/marcar", methods=["POST"])
def api_marcar():
    datos_req = request.get_json()
    nombre    = datos_req.get("nombre", "").strip()
    if not nombre:
        return jsonify({"ok": False, "error": "Nombre invalido"})
    ya_marcado = marcar_manual(nombre)
    return jsonify({"ok": True, "ya_marcado": ya_marcado, "nombre": nombre,
                    "hora": datetime.now().strftime("%H:%M:%S")})


@bp.route("/api/registros/<int:reg_id>", methods=["DELETE"])
def api_eliminar_registro(reg_id):
    from db.repositories.asistencia import eliminar
    eliminar(reg_id)
    invalidar_cache_marcados()
    return jsonify({"ok": True, "id": reg_id})


@bp.route("/api/reportes")
def api_reportes():
    registros, total_hoy, total_semana, total_personas = obtener_reportes()
    return jsonify({"registros": registros, "total_hoy": total_hoy,
                    "total_semana": total_semana, "total_personas": total_personas})


@bp.route("/api/exportar")
def api_exportar():
    output, filename = exportar_excel()
    return send_file(output, download_name=filename,
                     as_attachment=True,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
