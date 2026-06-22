# archivo: cache/marcados.py
# importa de: db/repositories/asistencia.py
# importado por: services/marcaje.py, workers/marcajes.py
"""
Cache en RAM de personas marcadas hoy.
"""
import threading
from datetime import date
from db.repositories import asistencia


_marcados_hoy = set()
_cache_fecha  = ""
_lock_cache   = threading.Lock()


def _asegurar_cache_fresca():
    global _cache_fecha, _marcados_hoy
    hoy = date.today().isoformat()
    with _lock_cache:
        if _cache_fecha != hoy:
            _marcados_hoy = asistencia.consultar_marcados_hoy()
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
