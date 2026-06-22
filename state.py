# archivo: state.py
# importa de: (ninguno)
# importado por: workers/camara.py, workers/reconocimiento.py, workers/marcajes.py
"""
Variables globales compartidas entre workers y sus locks asociados.
"""
import threading
from queue import Queue

ultimo_frame  = None
frame_anotado = None
lock_frame    = threading.Lock()

modo_pausa = False
lock_modo  = threading.Lock()

ultimo_marcaje = {}
lock_marcaje   = threading.Lock()

cola_frames   = Queue(maxsize=2)
cola_marcajes  = Queue()
