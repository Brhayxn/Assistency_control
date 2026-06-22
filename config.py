# archivo: config.py
# importa de: (ninguno)
# importado por: todos los demas modulos
"""
Constantes de configuracion del sistema de asistencia facial.
"""

CAMARA_URL  = "http://192.168.1.13:8080/video"
ARCHIVO_ENC = "datos/encodings.pkl"
ARCHIVO_DB  = "datos/asistencia.db"

UMBRAL   = 0.40
COOLDOWN = 2

SKIP_ACTIVO  = 2
SKIP_PARCIAL = 4
SKIP_IDLE    = 8
