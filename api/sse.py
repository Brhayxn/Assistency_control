# archivo: api/sse.py
# importa de: (ninguno)
# importado por: workers/marcajes.py, api/routes/stream.py
"""
Broker SSE para transmitir eventos de marcaje a los clientes web.
"""
import threading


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


def broadcast_marcaje(payload: dict):
    _broadcast_sse(payload)


def registrar_cliente_sse():
    from queue import Queue
    q = Queue(maxsize=20)
    with _lock_clientes:
        _sse_clientes.append(q)
    return q


def eliminar_cliente_sse(q):
    with _lock_clientes:
        try:
            _sse_clientes.remove(q)
        except ValueError:
            pass
