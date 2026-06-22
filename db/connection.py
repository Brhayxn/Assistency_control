# archivo: db/connection.py
# importa de: (ninguno — usa sqlite3 directamente)
# importado por: db/repositories/personas.py, db/repositories/asistencia.py
"""
Conexion a la base de datos SQLite y creacion de tablas.
"""
import sqlite3
import os
from config import ARCHIVO_DB


def db_connect():
    conn = sqlite3.connect(ARCHIVO_DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def iniciar_db():
    os.makedirs("datos", exist_ok=True)
    conn = sqlite3.connect(ARCHIVO_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS asistencia (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre  TEXT NOT NULL,
            fecha   TEXT NOT NULL,
            hora    TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS personas (
            id      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre  TEXT UNIQUE NOT NULL,
            creado  TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()
