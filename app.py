"""
api.py — Servidor principal v4 (InsightFace)
========================================================
Misma logica de marcaje que v3 (face_recognition), reemplazando
el motor de deteccion/embedding por InsightFace + ONNX Runtime.

Cambios respecto a v3:
  - face_recognition/dlib → InsightFace + ONNX Runtime
  - Embeddings de 512 dims (vs 128 de dlib)
  - similitud coseno en vez de distancia euclidiana
  - BGR nativo (sin conversion a RGB)
  - Resize manual eliminado (det_size manejado por InsightFace)
  - Hilo 3 dedicado exclusivamente a escribir marcajes en DB
    (el reconocedor solo encola nombres — nunca toca SQLite)

Instalacion:
  pip install insightface onnxruntime opencv-contrib-python flask openpyxl numpy

Ejecutar: python api.py
Panel:    http://localhost:5000
"""

import cv2
import insightface
from insightface.app import FaceAnalysis
import numpy as np
import sqlite3
import pickle
import os
import io
import threading
import time
import base64
import json
from queue import Queue, Empty
from datetime import datetime, date
from flask import Flask, Response, jsonify, request, send_file, render_template_string
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import os


app = Flask(__name__)

# ─── Configuracion ────────────────────────────────────────────────────────────
os.environ["OPENCV_FFMPEG_LOGLEVEL"] = "quiet"
CAMARA_URL  = "http://192.168.1.13:8080/video"
ARCHIVO_ENC = "datos/encodings.pkl"
ARCHIVO_DB  = "datos/asistencia.db"
UMBRAL      = 0.40   # distancia coseno — mas bajo = mas estricto
                     # rango tipico: 0.30 (muy estricto) — 0.50 (permisivo)
COOLDOWN    = 2      # segundos entre marcajes del mismo rostro

# ─── Constantes de deteccion ──────────────────────────────────────────────────

SKIP_ACTIVO  = 2
SKIP_PARCIAL = 4
SKIP_IDLE    = 8

# ─── Inicializacion InsightFace ───────────────────────────────────────────────

_face_app      = None
_face_app_lock = threading.Lock()


def get_face_app() -> FaceAnalysis:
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
    """
    Devuelve lista de dicts:
      { bbox: (x1,y1,x2,y2), embedding: np.array(512,), confianza: float }
    InsightFace acepta BGR directamente.
    """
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


def similitud_coseno(a: np.ndarray, b: np.ndarray) -> float:
    """Distancia coseno (0 = identicos, 2 = opuestos)."""
    a = a / (np.linalg.norm(a) + 1e-6)
    b = b / (np.linalg.norm(b) + 1e-6)
    return float(1.0 - np.dot(a, b))


def mejor_coincidencia(embedding: np.ndarray, datos: dict):
    """Retorna (nombre, distancia) del encoding mas cercano."""
    if not datos["nombres"]:
        return None, 999.0
    distancias = [similitud_coseno(embedding, enc) for enc in datos["encodings"]]
    idx = int(np.argmin(distancias))
    return datos["nombres"][idx], distancias[idx]

# ─── Estado compartido ────────────────────────────────────────────────────────

ultimo_frame  = None
frame_anotado = None
lock_frame    = threading.Lock()

modo_pausa = False
lock_modo  = threading.Lock()

ultimo_marcaje = {}   # nombre → timestamp, cooldown
lock_marcaje   = threading.Lock()

cola_frames   = Queue(maxsize=2)   # captura → reconocimiento
_cola_marcajes = Queue()           # reconocimiento → hilo de marcaje

# ─── SSE broker ───────────────────────────────────────────────────────────────

_sse_clientes   = []
_lock_clientes  = threading.Lock()
_sse_id_counter = 0


def _broadcast_sse(payload: dict):
    global _sse_id_counter
    _sse_id_counter += 1
    payload["sse_id"] = _sse_id_counter
    with _lock_clientes:
        for q in _sse_clientes:
            try:
                q.put_nowait(payload)
            except Exception:
                pass


def _registrar_cliente_sse():
    q = Queue(maxsize=20)
    with _lock_clientes:
        _sse_clientes.append(q)
    return q


def _eliminar_cliente_sse(q):
    with _lock_clientes:
        try:
            _sse_clientes.remove(q)
        except ValueError:
            pass

# ─── Cache RAM de marcados hoy ────────────────────────────────────────────────

_marcados_hoy = set()
_cache_fecha  = ""
_lock_cache   = threading.Lock()


def _asegurar_cache_fresca():
    global _cache_fecha, _marcados_hoy
    hoy = date.today().isoformat()
    with _lock_cache:
        if _cache_fecha != hoy:
            conn = db_connect()
            rows = conn.execute(
                "SELECT DISTINCT nombre FROM asistencia WHERE fecha=?", (hoy,)
            ).fetchall()
            conn.close()
            _marcados_hoy = {r[0] for r in rows}
            _cache_fecha  = hoy


def esta_marcado_hoy_rapido(nombre: str) -> bool:
    _asegurar_cache_fresca()
    with _lock_cache:
        return nombre in _marcados_hoy


def marcar_en_cache(nombre: str):
    with _lock_cache:
        _marcados_hoy.add(nombre)


def invalidar_cache_marcados():
    global _cache_fecha
    with _lock_cache:
        _cache_fecha = ""

# ─── Base de datos ────────────────────────────────────────────────────────────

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


def db_connect():
    conn = sqlite3.connect(ARCHIVO_DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def registrar_marcaje_db(nombre: str):
    conn  = db_connect()
    ahora = datetime.now()
    conn.execute(
        "INSERT INTO asistencia (nombre, fecha, hora) VALUES (?,?,?)",
        (nombre, ahora.strftime("%Y-%m-%d"), ahora.strftime("%H:%M:%S"))
    )
    conn.commit()
    conn.close()

# ─── Encodings con cache ──────────────────────────────────────────────────────

_cache_encodings = {"nombres": [], "encodings": []}
_cache_mtime     = 0


def cargar_encodings() -> dict:
    global _cache_encodings, _cache_mtime
    if not os.path.exists(ARCHIVO_ENC):
        return {"nombres": [], "encodings": []}
    mtime = os.path.getmtime(ARCHIVO_ENC)
    if mtime != _cache_mtime:
        with open(ARCHIVO_ENC, "rb") as f:
            _cache_encodings = pickle.load(f)
        _cache_mtime = mtime
    return _cache_encodings


def guardar_encodings(datos: dict):
    os.makedirs("datos", exist_ok=True)
    with open(ARCHIVO_ENC, "wb") as f:
        pickle.dump(datos, f)

# ─── Hilo 1: captura de camara ────────────────────────────────────────────────

def loop_camara():
    global ultimo_frame, frame_anotado

    print(f"[camara] Conectando a {CAMARA_URL}...")
    cam = cv2.VideoCapture(CAMARA_URL)

    if not cam.isOpened():
        print("[camara] ERROR: no se pudo abrir la camara")
        return

    print("[camara] Stream iniciado OK")

    while True:
        ret, frame = cam.read()
        if not ret:
            print("[camara] Sin senal, reintentando...")
            time.sleep(1)
            cam = cv2.VideoCapture(CAMARA_URL)
            continue

        with lock_frame:
            ultimo_frame  = frame
            frame_anotado = frame.copy()

        if cola_frames.full():
            try:
                cola_frames.get_nowait()
            except Empty:
                pass
        cola_frames.put(frame)

# ─── Hilo 2: reconocimiento con InsightFace ───────────────────────────────────
# Solo detecta y encola nombres — NUNCA escribe en DB

def loop_reconocimiento():
    global frame_anotado

    get_face_app()   # precalentar modelo

    frame_count = 0
    intervalo   = SKIP_IDLE

    while True:
        try:
            frame = cola_frames.get(timeout=1)
        except Empty:
            continue

        frame_count += 1
        if frame_count % intervalo != 0:
            continue

        with lock_modo:
            pausado = modo_pausa
        if pausado:
            continue

        datos = cargar_encodings()
        if not datos["nombres"]:
            intervalo = SKIP_IDLE
            continue

        anotado      = frame.copy()
        ahora        = time.time()
        hay_conocido = False

        rostros = detectar_rostros(frame)

        for r in rostros:
            x1, y1, x2, y2       = r["bbox"]
            nombre_enc, distancia = mejor_coincidencia(r["embedding"], datos)

            if nombre_enc and distancia < UMBRAL:
                confianza    = 1.0 - distancia
                hay_conocido = True

                _cola_marcajes.put({
                    "nombre":    nombre_enc,
                    "confianza": int(confianza * 100),
                    "timestamp": ahora,
                })

                color = (0, 220, 0)
                label = f"{nombre_enc} {int(confianza*100)}%"
            else:
                color = (0, 0, 220)
                label = "Desconocido"

            cv2.rectangle(anotado, (x1, y1), (x2, y2), color, 2)
            cv2.rectangle(anotado, (x1, y2), (x2, y2+28), color, cv2.FILLED)
            cv2.putText(anotado, label, (x1+4, y2+20),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

        # Ajuste adaptativo del intervalo
        intervalo = SKIP_ACTIVO if hay_conocido else (SKIP_PARCIAL if rostros else SKIP_IDLE)

        hora_str = datetime.now().strftime("%H:%M:%S")
        cv2.putText(anotado, hora_str, (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        if pausado:
            cv2.putText(anotado, "MODO REGISTRO", (10, 60),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 200, 255), 2)

        with lock_frame:
            frame_anotado = anotado

# ─── Hilo 3: marcaje en DB (corre siempre, independiente de la API) ───────────

def loop_marcajes():
    """
    Unico responsable de escribir en la tabla asistencia.
    El hilo de reconocimiento solo encola — este hilo persiste y consume.

    Dos cooldowns independientes:
      COOLDOWN       — evita escribir el mismo marcaje varias veces en DB
      COOLDOWN_AVISO — controla cada cuanto se repite el SSE "ya marcado"
                       para que el operador vea el aviso aunque la persona
                       siga frente a la camara
    """
    COOLDOWN_AVISO = 3   # segundos entre avisos "ya marcado" al frontend

    print("[marcajes] Hilo de marcaje iniciado")

    ultimo_aviso = {}   # nombre → timestamp del ultimo SSE emitido

    while True:
        try:
            item   = _cola_marcajes.get(timeout=5)
            nombre = item["nombre"]
            ahora  = item["timestamp"]

            # ── Cooldown de marcaje (evita duplicados en DB) ───────────────
            with lock_marcaje:
                ultimo       = ultimo_marcaje.get(nombre, 0)
                puede_marcar = (ahora - ultimo) > COOLDOWN
                if puede_marcar:
                    ultimo_marcaje[nombre] = ahora

            if not puede_marcar:
                continue

            # ── Verificar si ya esta marcado hoy ──────────────────────────
            ya_estaba = esta_marcado_hoy_rapido(nombre)

            if not ya_estaba:
                registrar_marcaje_db(nombre)
                marcar_en_cache(nombre)
                recien = True
                print(f"[marcajes] ✓ {nombre} — {datetime.now().strftime('%H:%M:%S')}")
            else:
                recien = False

            # ── SSE ───────────────────────────────────────────────────────
            # recien=True  → siempre emitir (marcaje nuevo)
            # ya_estaba    → emitir cada COOLDOWN_AVISO seg (recordatorio)
            # ninguno      → no emitir
            ultimo_av    = ultimo_aviso.get(nombre, 0)
            debe_avisar  = recien or (ya_estaba and (ahora - ultimo_av) > COOLDOWN_AVISO)

            if debe_avisar:
                ultimo_aviso[nombre] = ahora
                _broadcast_sse({
                    "nombre":        nombre,
                    "ya_registrado": ya_estaba,
                    "confianza":     item.get("confianza", 0),
                    "timestamp":     ahora,
                    "recien":        recien,
                })

        except Empty:
            continue   # timeout normal — sigue esperando
        except Exception as e:
            print(f"[marcajes] ERROR: {e}")
            time.sleep(0.5)

# ─── MJPEG stream ─────────────────────────────────────────────────────────────

def generar_stream(anotado: bool = True):
    while True:
        with lock_frame:
            f     = frame_anotado if anotado else ultimo_frame
            frame = f.copy() if f is not None else None

        if frame is None:
            time.sleep(0.05)
            continue

        _, buf = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        yield (b"--frame\r\n"
               b"Content-Type: image/jpeg\r\n\r\n" +
               buf.tobytes() + b"\r\n")
        time.sleep(0.04)

# ─── Endpoints de streaming ───────────────────────────────────────────────────

@app.route("/api/stream")
def api_stream():
    return Response(generar_stream(anotado=True),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/stream/limpio")
def api_stream_limpio():
    return Response(generar_stream(anotado=False),
                    mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/api/snapshot")
def api_snapshot():
    with lock_frame:
        frame = ultimo_frame.copy() if ultimo_frame is not None else None
    if frame is None:
        return jsonify({"error": "Sin senal de camara"}), 503
    _, buf = cv2.imencode(".jpg", frame)
    return Response(buf.tobytes(), mimetype="image/jpeg")

# ─── SSE ──────────────────────────────────────────────────────────────────────

@app.route("/api/eventos-marcaje")
def api_eventos_marcaje():
    cola_cliente = _registrar_cliente_sse()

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
            _eliminar_cliente_sse(cola_cliente)

    return Response(
        generar(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control":     "no-cache",
            "Connection":        "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

# ─── Endpoints REST ───────────────────────────────────────────────────────────

@app.route("/api/registrar", methods=["POST"])
def api_registrar():
    datos_req         = request.get_json()
    nombre            = datos_req.get("nombre", "").strip()
    usar_frame_actual = datos_req.get("usar_frame_actual", False)
    foto_b64          = datos_req.get("foto", "")

    if not nombre:
        return jsonify({"ok": False, "error": "Nombre invalido"})

    if usar_frame_actual:
        with lock_frame:
            frame = ultimo_frame.copy() if ultimo_frame is not None else None
        if frame is None:
            return jsonify({"ok": False, "error": "Sin senal de camara"})
        img = frame
    else:
        if not foto_b64:
            return jsonify({"ok": False, "error": "Sin imagen"})
        _, encoded = foto_b64.split(",", 1)
        img_bytes  = base64.b64decode(encoded)
        np_arr     = np.frombuffer(img_bytes, np.uint8)
        img        = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    rostros = detectar_rostros(img)

    if not rostros:
        return jsonify({"ok": False, "error": "No se detecto ningun rostro. Mejora la iluminacion."})
    if len(rostros) > 1:
        return jsonify({"ok": False, "error": f"Se detectaron {len(rostros)} rostros. Debe estar solo."})

    embedding = rostros[0]["embedding"]
    datos     = cargar_encodings()

    if nombre in datos["nombres"]:
        idx = datos["nombres"].index(nombre)
        datos["encodings"][idx] = embedding
    else:
        datos["nombres"].append(nombre)
        datos["encodings"].append(embedding)

    guardar_encodings(datos)

    os.makedirs("datos/personas", exist_ok=True)
    cv2.imwrite(f"datos/personas/{nombre}.jpg", img)

    conn = db_connect()
    conn.execute(
        "INSERT OR REPLACE INTO personas (nombre, creado) VALUES (?,?)",
        (nombre, datetime.now().isoformat()))
    conn.commit()
    conn.close()

    # Forzar recarga del cache de encodings en el hilo de reconocimiento
    global _cache_mtime
    _cache_mtime = 0

    return jsonify({"ok": True, "mensaje": f"{nombre} registrado correctamente"})


@app.route("/api/pausa", methods=["POST"])
def api_pausa():
    global modo_pausa
    datos = request.get_json()
    with lock_modo:
        modo_pausa = datos.get("pausar", False)
    estado = "pausado" if modo_pausa else "activo"
    print(f"[modo] Marcaje {estado}")
    return jsonify({"ok": True, "modo": estado})


@app.route("/api/marcar", methods=["POST"])
def api_marcar():
    datos_req = request.get_json()
    nombre    = datos_req.get("nombre", "").strip()
    if not nombre:
        return jsonify({"ok": False, "error": "Nombre invalido"})
    if esta_marcado_hoy_rapido(nombre):
        return jsonify({"ok": True, "ya_marcado": True, "nombre": nombre})
    registrar_marcaje_db(nombre)
    marcar_en_cache(nombre)
    return jsonify({"ok": True, "ya_marcado": False, "nombre": nombre,
                    "hora": datetime.now().strftime("%H:%M:%S")})


@app.route("/api/personas")
def api_personas():
    datos = cargar_encodings()
    return jsonify({"nombres": datos["nombres"], "total": len(datos["nombres"])})


@app.route("/api/registros/<int:reg_id>", methods=["DELETE"])
def api_eliminar_registro(reg_id):
    conn = db_connect()
    conn.execute("DELETE FROM asistencia WHERE id=?", (reg_id,))
    conn.commit()
    conn.close()
    invalidar_cache_marcados()
    return jsonify({"ok": True, "id": reg_id})


@app.route("/api/reportes")
def api_reportes():
    if not os.path.exists(ARCHIVO_DB):
        return jsonify({"registros": [], "total_hoy": 0, "total_semana": 0, "total_personas": 0})
    conn = db_connect()
    hoy  = date.today().isoformat()
    registros      = [dict(r) for r in conn.execute(
        "SELECT id, nombre, fecha, hora FROM asistencia ORDER BY fecha DESC, hora DESC LIMIT 200")]
    total_hoy      = conn.execute("SELECT COUNT(*) FROM asistencia WHERE fecha=?", (hoy,)).fetchone()[0]
    total_semana   = conn.execute("SELECT COUNT(*) FROM asistencia WHERE fecha >= date('now','-7 days')").fetchone()[0]
    total_personas = conn.execute("SELECT COUNT(DISTINCT nombre) FROM asistencia").fetchone()[0]
    conn.close()
    return jsonify({"registros": registros, "total_hoy": total_hoy,
                    "total_semana": total_semana, "total_personas": total_personas})


@app.route("/api/exportar")
def api_exportar():
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Asistencia"
    hoy = date.today().strftime("%d-%m-%Y")
    ws.merge_cells("A1:C1")
    ws["A1"]           = f"Registro de Asistencia — {hoy}"
    ws["A1"].font      = Font(bold=True, size=13)
    ws["A1"].alignment = Alignment(horizontal="center")
    for col, h in enumerate(["Nombre", "Fecha", "Hora"], 1):
        cell           = ws.cell(row=2, column=col, value=h)
        cell.font      = Font(bold=True, color="FFFFFF")
        cell.fill      = PatternFill("solid", fgColor="0F172A")
        cell.alignment = Alignment(horizontal="center")
    if os.path.exists(ARCHIVO_DB):
        conn = db_connect()
        for i, row in enumerate(conn.execute(
                "SELECT nombre, fecha, hora FROM asistencia ORDER BY fecha DESC, hora"), 3):
            for j, val in enumerate(row, 1):
                ws.cell(row=i, column=j, value=val)
        conn.close()
    ws.column_dimensions["A"].width = 25
    ws.column_dimensions["B"].width = 15
    ws.column_dimensions["C"].width = 18
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return send_file(output, download_name=f"asistencia_{hoy}.xlsx",
                     as_attachment=True,
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/api/estado")
def api_estado():
    with lock_modo:
        pausado = modo_pausa
    with lock_frame:
        tiene_camara = ultimo_frame is not None
    datos = cargar_encodings()
    return jsonify({
        "camara_ok":    tiene_camara,
        "marcaje":      "pausado" if pausado else "activo",
        "personas":     len(datos["nombres"]),
        "clientes_sse": len(_sse_clientes),
        "cola_marcajes": _cola_marcajes.qsize(),
    })


@app.route("/")
def index():
    return render_template_string("Hola")

# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    iniciar_db()
    get_face_app()   # precalentar modelo en hilo principal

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

    app.run(debug=False, host="0.0.0.0", port=5000, threaded=True)