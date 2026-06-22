# archivo: main.py
# importa de: db/connection.py, core/face_engine.py, workers/, api/
# importado por: (ninguno — punto de entrada)
"""
Punto de entrada del sistema de asistencia facial.
"""
import threading
import time
from db.connection import iniciar_db
from core.face_engine import get_face_app
from workers.camara import loop_camara
from workers.reconocimiento import loop_reconocimiento
from workers.marcajes import loop_marcajes
from api import create_app
from config import CAMARA_URL


if __name__ == "__main__":
    iniciar_db()
    get_face_app()

    hilo_cam     = threading.Thread(target=loop_camara,         daemon=True)
    hilo_rec     = threading.Thread(target=loop_reconocimiento, daemon=True)
    hilo_marcaje = threading.Thread(target=loop_marcajes,       daemon=True)

    hilo_cam.start()
    hilo_rec.start()
    hilo_marcaje.start()

    print("Esperando conexion de camara...")
    time.sleep(2)

    print("\n" + "=" * 50)
    print("  Sistema de Asistencia Facial v4 — InsightFace")
    print("=" * 50)
    print(f"  Camara:  {CAMARA_URL}")
    print("  Panel:   http://localhost:5000")
    print("  Ctrl+C para detener\n")

    app = create_app()
    app.run(debug=False, host="0.0.0.0", port=5000, threaded=True)
