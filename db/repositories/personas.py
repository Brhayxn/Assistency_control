# archivo: db/repositories/personas.py
# importa de: db/connection.py
# importado por: services/registro.py
"""
Repositorio para la tabla personas.
"""
from datetime import datetime
from db.connection import db_connect


def registrar(nombre: str) -> None:
    conn = db_connect()
    conn.execute(
        "INSERT OR REPLACE INTO personas (nombre, creado) VALUES (?,?)",
        (nombre, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def consultar():
    conn = db_connect()
    rows = conn.execute("SELECT nombre FROM personas").fetchall()
    conn.close()
    return [r[0] for r in rows]
