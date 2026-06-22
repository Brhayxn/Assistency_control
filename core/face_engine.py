# archivo: core/face_engine.py
# importa de: (ninguno)
# importado por: workers/reconocimiento.py, services/registro.py
"""
Motor de deteccion y embedding de rostros usando InsightFace.
"""
import threading
import insightface
from insightface.app import FaceAnalysis


_face_app      = None
_face_app_lock = threading.Lock()


def get_face_app():
    global _face_app
    if _face_app is None:
        with _face_app_lock:
            if _face_app is None:
                print("[insightface] Cargando modelo buffalo_s...")
                fa = FaceAnalysis(
                    name="buffalo_s",
                    providers=["CPUExecutionProvider"]
                )
                fa.prepare(ctx_id=0, det_size=(320, 320))
                _face_app = fa
                print("[insightface] Modelo listo")
    return _face_app


def detectar_rostros(frame):
    fa      = get_face_app()
    rostros = fa.get(frame)
    return [
        {
            "bbox":      tuple(int(v) for v in r.bbox),
            "embedding": r.embedding,
            "confianza": float(r.det_score),
        }
        for r in rostros
    ]
