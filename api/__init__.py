# archivo: api/__init__.py
# importa de: (ninguno)
# importado por: main.py
"""
Modulo API — crea y configura la aplicacion Flask.
"""
import os
from flask import Flask
from api.routes import stream, personas, asistencia, sistema


def create_app():
    os.environ["OPENCV_FFMPEG_LOGLEVEL"] = "quiet"
    app = Flask(__name__)

    app.register_blueprint(stream.bp)
    app.register_blueprint(personas.bp)
    app.register_blueprint(asistencia.bp)
    app.register_blueprint(sistema.bp)

    return app
