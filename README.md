# Control de Asistencia Facial

Sistema local de asistencia con reconocimiento facial. El backend captura video desde una camara IP, detecta rostros con InsightFace, registra marcajes en SQLite y expone una API Flask. El frontend React/Vite consume esa API para registrar personas, ver estado, consultar reportes y exportar asistencia.

## Caracteristicas

- Reconocimiento facial con InsightFace y ONNX Runtime.
- Captura de video desde una URL configurada en `config.py`.
- Marcaje automatico con cooldown para evitar duplicados.
- Registro manual de asistencia.
- Registro de personas desde foto o frame actual.
- Streaming MJPEG de la camara y eventos SSE de marcaje.
- Reportes y exportacion a Excel.
- Persistencia local en `datos/asistencia.db` y `datos/encodings.pkl`.

## Estructura

```text
.
├── main.py                 # Punto de entrada del backend modular
├── config.py               # Configuracion de camara, DB, umbral y cooldown
├── api/                    # App Flask, rutas REST, stream y SSE
├── workers/                # Hilos de camara, reconocimiento y marcajes
├── core/                   # Motor facial y comparacion de embeddings
├── services/               # Logica de registro, marcaje y reportes
├── db/                     # Conexion SQLite y repositorios
├── cache/                  # Cache de encodings y marcados del dia
├── datos/                  # Base de datos, embeddings e imagenes locales
└── frontend/               # Interfaz React + Vite
```

> Nota: `app.py` contiene una version monolitica anterior. Para el flujo actual usa `main.py`.

## Requisitos

- Python 3.10 o superior recomendado.
- Node.js y npm para el frontend.
- Una camara IP o app de camara que entregue un stream compatible con OpenCV.

Dependencias Python usadas por el proyecto:

```bash
pip install flask insightface onnxruntime opencv-contrib-python numpy openpyxl
```

Si usas GPU o un entorno especifico de ONNX Runtime, instala el paquete correspondiente segun tu plataforma.

## Configuracion

Edita `config.py` antes de iniciar el sistema:

```python
CAMARA_URL  = "http://192.168.1.13:8080/video"
ARCHIVO_ENC = "datos/encodings.pkl"
ARCHIVO_DB  = "datos/asistencia.db"

UMBRAL   = 0.40
COOLDOWN = 2
```

- `CAMARA_URL`: URL del stream de video.
- `UMBRAL`: distancia coseno maxima para aceptar una coincidencia. Mas bajo es mas estricto.
- `COOLDOWN`: segundos minimos entre marcajes del mismo rostro.

## Ejecucion

### Backend

Desde la raiz del proyecto:

```bash
python main.py
```

El backend queda disponible en:

```text
http://localhost:5000
```

Al iniciar, el sistema crea las tablas necesarias en `datos/asistencia.db` si no existen.

### Frontend

En otra terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite levanta la interfaz normalmente en:

```text
http://localhost:5173
```

El frontend tiene configurado un proxy para enviar las rutas `/api` al backend en `http://localhost:5000`.

## API principal

| Metodo | Ruta | Descripcion |
| --- | --- | --- |
| `GET` | `/api/estado` | Estado de camara, marcaje, personas y cola de marcajes. |
| `POST` | `/api/pausa` | Pausa o reanuda el marcaje automatico. |
| `GET` | `/api/stream` | Stream MJPEG con anotaciones. |
| `GET` | `/api/stream/limpio` | Stream MJPEG sin anotaciones. |
| `GET` | `/api/snapshot` | Captura JPG del frame actual. |
| `GET` | `/api/eventos-marcaje` | Eventos SSE de marcajes detectados. |
| `POST` | `/api/registrar` | Registra o actualiza una persona. |
| `GET` | `/api/personas` | Lista personas registradas. |
| `POST` | `/api/marcar` | Crea un marcaje manual. |
| `GET` | `/api/reportes` | Devuelve registros y totales. |
| `GET` | `/api/exportar` | Descarga reporte Excel. |
| `DELETE` | `/api/registros/<id>` | Elimina un registro de asistencia. |

Ejemplo para pausar el marcaje automatico:

```bash
curl -X POST http://localhost:5000/api/pausa \
  -H "Content-Type: application/json" \
  -d '{"pausar": true}'
```

## Datos locales

El directorio `datos/` guarda informacion generada por la aplicacion:

- `asistencia.db`: base de datos SQLite con personas y registros.
- `encodings.pkl`: embeddings faciales serializados.
- `personas/`: fotos guardadas al registrar personas.

Estos archivos contienen datos sensibles. Evita publicarlos en repositorios compartidos.

## Flujo de funcionamiento

1. `main.py` inicializa la base de datos y el modelo facial.
2. `workers/camara.py` captura frames desde `CAMARA_URL`.
3. `workers/reconocimiento.py` detecta rostros, compara embeddings y encola coincidencias.
4. `workers/marcajes.py` registra la asistencia y notifica eventos SSE.
5. La API Flask sirve streams, reportes, acciones manuales y registro de personas.
6. El frontend consume la API mediante el proxy de Vite.

## Desarrollo

Comandos utiles del frontend:

```bash
cd frontend
npm run dev
npm run build
npm run lint
```

Para reiniciar los datos de prueba, detiene la aplicacion y elimina o respalda los archivos dentro de `datos/` segun corresponda.
