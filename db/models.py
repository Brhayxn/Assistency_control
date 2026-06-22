# archivo: db/models.py
# importa de: (ninguno)
# importado por: db/repositories/personas.py, db/repositories/asistencia.py
"""
Modelos de datos — estructura de las tablas de la base de datos.
Preparados para ORM futuro, actualmente son solo clases de datos.
"""
from dataclasses import dataclass
from datetime import date, time


@dataclass
class Asistencia:
    id: int
    nombre: str
    fecha: str
    hora: str


@dataclass
class Persona:
    id: int
    nombre: str
    creado: str
