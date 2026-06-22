# archivo: api/routes/stream.py
# importa de: state.py, api/sse.py
# importado por: api/__init__.py
"""
Rutas de streaming de video y eventos SSE.
"""
import cv2
import time
from queue import Empty
from flask import Blueprint, Response, request
import json
import state
from state import lock_frame
from api.sse import registrar_cliente_sse, eliminar_cliente_sse


bp = Blueprint("stream", __name__)


def generar_stream(anotado: bool = True):
    while True:
        with lock_frame:
            f     = state.frame_anotado if anotado else state.ultimo_frame
            frame = f.copy() if f is not None else None
        if frame is None:
            time.sleep(0.05)
            continue
        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" +
               buf.tobytes() + b"\r\n")
        time.sleep(0.04)


@bp.route("/api/stream")
def api_stream():
    return Response(generar_stream(anotado=True),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@bp.route("/api/stream/limpio")
def api_stream_limpio():
    return Response(generar_stream(anotado=False),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@bp.route("/api/snapshot")
def api_snapshot():
    with lock_frame:
        frame = state.ultimo_frame.copy() if state.ultimo_frame is not None else None
    if frame is None:
        return {"error": "Sin senal de camara"}, 503
    _, buf = cv2.imencode(".jpg", frame)
    return Response(buf.tobytes(), mimetype="image/jpeg")


@bp.route("/api/eventos-marcaje")
def api_eventos_marcaje():
    from flask import jsonify
    cola_cliente = registrar_cliente_sse()

    def generar():
        try:
            while True:
                try:
                    payload = cola_cliente.get(timeout=15)
                    data    = json.dumps({
                        "nombre":        payload["nombre"],
                        "ya_registrado": payload["ya_registrado"],
                        "confianza":     payload.get("confianza", 0),
                        "timestamp":     payload["timestamp"],
                        "recien":        payload.get("recien", False),
                    })
                    yield f"id: {payload.get('sse_id', 0)}\ndata: {data}\n\n"
                except Empty:
                    yield ": heartbeat\n\n"
        except GeneratorExit:
            pass
        finally:
            eliminar_cliente_sse(cola_cliente)

    return Response(
        generar(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control":     "no-cache",
            "Connection":         "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
