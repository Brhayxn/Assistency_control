# archivo: services/marcaje.py
# importa de: db/repositories/asistencia.py, cache/marcados.py, config.py, state.py
# importado por: api/routes/asistencia.py, workers/marcajes.py

from db.repositories.asistencia import registrar as registrar_asistencia
from cache.marcados import esta_marcado_hoy_rapido, marcar_en_cache
from state import lock_marcaje, ultimo_marcaje
from config import COOLDOWN


def marcar_persona(nombre: str, ahora: float) -> tuple[bool, bool, bool]:
    """
    Retorna (puede_marcar, recien_marcado, ya_estaba)

    puede_marcar  → pasó el cooldown, el proceso debe continuar
    recien_marcado → se escribió en DB ahora mismo
    ya_estaba      → ya tenía marcaje hoy
    """
    with lock_marcaje:
        ultimo       = ultimo_marcaje.get(nombre, 0)
        puede_marcar = (ahora - ultimo) > COOLDOWN
        if puede_marcar:
            ultimo_marcaje[nombre] = ahora

    if not puede_marcar:
        return False, False, False

    ya_estaba = esta_marcado_hoy_rapido(nombre)

    if not ya_estaba:
        registrar_asistencia(nombre)
        marcar_en_cache(nombre)
        return True, True, False   # puede, recien, ya_estaba

    return True, False, True       # puede, recien, ya_estaba


def marcar_manual(nombre: str):
    """Marcaje forzado desde la API. Retorna True si ya estaba marcado."""
    if esta_marcado_hoy_rapido(nombre):
        return True
    registrar_asistencia(nombre)
    marcar_en_cache(nombre)
    return False