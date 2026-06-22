import { useState, useEffect, useRef } from 'react';

function Registro({ onBack }) {
  const [nombre, setNombre] = useState('');
  const [mensaje, setMensaje] = useState({ texto: '', tipo: '' });
  const [loading, setLoading] = useState(false);
  const [streamSrc, setStreamSrc] = useState('');
  const [captured, setCaptured] = useState(false);
  const videoRef = useRef(null);

  useEffect(() => {
    setStreamSrc('/api/stream/limpio?' + Date.now());
    
    fetch('/api/pausa', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ pausar: true })
    });

    return () => {
      fetch('/api/pausa', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pausar: false })
      });
    };
  }, []);

  const capturarYRegistrar = async () => {
    const nombreTrim = nombre.trim();
    if (!nombreTrim) {
      setMensaje({ texto: 'Ingresa un nombre', tipo: 'info' });
      return;
    }

    setLoading(true);
    setCaptured(false);
    setMensaje({ texto: 'Capturando y procesando...', tipo: 'info' });

    try {
      const res = await fetch('/api/registrar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          nombre: nombreTrim, 
          usar_frame_actual: true 
        })
      });
      const data = await res.json();

      if (data.ok) {
        setMensaje({ texto: `Registro exitoso: ${data.mensaje}`, tipo: 'success' });
        setNombre('');
        setCaptured(true);
        setTimeout(() => {
          setMensaje({ texto: '', tipo: '' });
          setCaptured(false);
        }, 3000);
      } else {
        setMensaje({ texto: data.error || 'Error en el registro', tipo: 'error' });
      }
    } catch (err) {
      setMensaje({ texto: 'Error de conexión con el servidor', tipo: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !loading) {
      capturarYRegistrar();
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={onBack}
            className="w-10 h-10 rounded-xl bg-slate-800/50 flex items-center justify-center text-slate-400 hover:text-white hover:bg-slate-700/50 transition-all"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
          </button>
          <div>
            <h2 className="text-xl font-semibold text-white">Registrar Nueva Persona</h2>
            <p className="text-sm text-slate-500">Captura el rostro para reconocimiento facial</p>
          </div>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="relative bg-black">
          <img 
            ref={videoRef}
            src={streamSrc}
            alt="Stream de cámara"
            className="w-full aspect-video object-contain"
          />
          <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
            <div className={`w-64 h-64 rounded-3xl border-4 transition-all duration-300 ${
              captured 
                ? 'border-emerald-500 bg-emerald-500/10' 
                : 'border-cyan-500/50'
            }`}>
              <div className="absolute -top-1 -left-1 w-6 h-6 border-t-4 border-l-4 border-cyan-400 rounded-tl-xl" />
              <div className="absolute -top-1 -right-1 w-6 h-6 border-t-4 border-r-4 border-cyan-400 rounded-tr-xl" />
              <div className="absolute -bottom-1 -left-1 w-6 h-6 border-b-4 border-l-4 border-cyan-400 rounded-bl-xl" />
              <div className="absolute -bottom-1 -right-1 w-6 h-6 border-b-4 border-r-4 border-cyan-400 rounded-br-xl" />
            </div>
          </div>
          <div className="absolute top-4 left-4 flex items-center gap-2">
            <span className="flex items-center gap-2 px-3 py-1.5 bg-black/60 backdrop-blur-sm rounded-full text-xs text-white">
              <span className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
              EN VIVO
            </span>
          </div>
          <div className="absolute bottom-4 left-4 right-4">
            <p className="text-center text-sm text-white/70 bg-black/40 backdrop-blur-sm rounded-lg px-4 py-2">
              Posiciona el rostro dentro del recuadro
            </p>
          </div>
        </div>
      </div>

      <div className="card p-6 space-y-5">
        <div>
          <label className="block text-sm font-medium text-slate-300 mb-2">Nombre completo</label>
          <input
            type="text"
            value={nombre}
            onChange={(e) => setNombre(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ej: Juan Pérez"
            disabled={loading}
            className="w-full"
          />
        </div>

        <button
          onClick={capturarYRegistrar}
          disabled={loading}
          className="btn-primary w-full flex items-center justify-center gap-2 py-3.5"
        >
          {loading ? (
            <>
              <div className="w-5 h-5 border-2 border-slate-900/30 border-t-slate-900 rounded-full animate-spin" />
              Procesando...
            </>
          ) : (
            <>
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
              Capturar y Registrar
            </>
          )}
        </button>

        {mensaje.texto && (
          <div className={`text-sm text-center py-3 px-4 rounded-xl animate-fade-in ${
            mensaje.tipo === 'success' ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' :
            mensaje.tipo === 'error' ? 'bg-red-500/15 text-red-400 border border-red-500/30' :
            'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
          }`}>
            {mensaje.texto}
          </div>
        )}
      </div>

      <div className="card p-4 flex items-start gap-4 border-amber-500/20 bg-amber-500/5">
        <div className="w-10 h-10 rounded-lg bg-amber-500/10 flex items-center justify-center flex-shrink-0">
          <svg className="w-5 h-5 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        </div>
        <div>
          <p className="text-amber-200/90 text-sm font-medium mb-1">Recomendaciones</p>
          <ul className="text-amber-200/70 text-sm space-y-1">
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400/70" />
              Buena iluminación frontal
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400/70" />
              Una sola persona frente a la cámara
            </li>
            <li className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-amber-400/70" />
              Rostro visible sin obstrucciones
            </li>
          </ul>
        </div>
      </div>
    </div>
  );
}

export default Registro;
