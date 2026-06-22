# archivo: db/repositories/asistencia.py
# importa de: db/connection.py, config.py
# importado por: services/marcaje.py, services/reporte.py
"""
Repositorio para la tabla asistencia.
"""
from datetime import datetime, date
from db.connection import db_connect
from config import ARCHIVO_DB


def registrar(nombre: str) -> None:
    conn  = db_connect()
    ahora = datetime.now()
    conn.execute(
        "INSERT INTO asistencia (nombre, fecha, hora) VALUES (?,?,?)",
        (nombre, ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M:%S"))
    )
    conn.commit()
    conn.close()


def consultar(fecha: str = None, limite: int = 200):
    conn = db_connect()
    if fecha:
        rows = conn.execute(
            "SELECT id, nombre, fecha, hora FROM asistencia WHERE fecha=? ORDER BY fecha DESC, hora DESC LIMIT ?",
            (fecha, limite)).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, nombre, fecha, hora FROM asistencia ORDER BY fecha DESC, hora DESC LIMIT ?",
            (limite,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def consultar_totales():
    conn = db_connect()
    hoy = date.today().isoformat()
    total_hoy      = conn.execute("SELECT COUNT(*) FROM asistencia WHERE fecha=?", (hoy,)).fetchone()[0]
    total_semana   = conn.execute("SELECT COUNT(*) FROM asistencia WHERE fecha >= date('now','-7 days')").fetchone()[0]
    total_personas = conn.execute("SELECT COUNT(DISTINCT nombre) FROM asistencia").fetchone()[0]
    conn.close()
    return total_hoy, total_semana, total_personas


def consultar_marcados_hoy():
    conn = db_connect()
    hoy = date.today().isoformat()
    rows = conn.execute(
        "SELECT DISTINCT nombre FROM asistencia WHERE fecha=?", (hoy,)
    ).fetchall()
    conn.close()
    return {r[0] for r in rows}


def eliminar(reg_id: int) -> None:
    conn = db_connect()
    conn.execute("DELETE FROM asistencia WHERE id=?", (reg_id,))
    conn.commit()
    conn.close()


def consultar_todos_export():
    conn = db_connect()
    rows = conn.execute("SELECT nombre, fecha, hora FROM asistencia ORDER BY fecha DESC, hora").fetchall()
    conn.close()
    return rows
