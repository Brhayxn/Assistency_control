import { useState, useEffect, useRef, useCallback } from 'react';

const DISPLAY_MS     = 3000;
const LOCK_RECIEN_MS = 5000;

function Marcaje() {
  const [deteccion, setDeteccion]       = useState(null);
  const [sseConectado, setSseConectado] = useState(false);
  const colaRef      = useRef([]);
  const locksRef     = useRef({});
  const mostrandoRef = useRef(false);
  const turnoRef     = useRef(null);
  const evtRef       = useRef(null);
  const reconectRef  = useRef(null);

  const mostrarSiguiente = useCallback(() => {
    if (colaRef.current.length === 0) {
      mostrandoRef.current = false;
      setDeteccion(null);
      return;
    }

    const siguiente = colaRef.current.shift();
    mostrandoRef.current = true;
    setDeteccion(siguiente);

    turnoRef.current = setTimeout(() => {
      mostrarSiguiente();
    }, DISPLAY_MS);
  }, []);

  const encolar = useCallback((payload) => {
    const { nombre, ya_registrado, confianza = 0, recien = false } = payload;
    const ahora = Date.now();

    if (recien) {
      locksRef.current[nombre] = ahora + LOCK_RECIEN_MS;
    } else {
      const lockHasta = locksRef.current[nombre] ?? 0;
      if (ahora < lockHasta) return;
    }

    const enCola = colaRef.current.findIndex(e => e.nombre === nombre);
    const entrada = { nombre, ya_registrado: recien ? false : ya_registrado, confianza, recien };

    if (enCola !== -1) {
      colaRef.current[enCola] = entrada;
    } else {
      colaRef.current.push(entrada);
    }

    if (!mostrandoRef.current) {
      mostrarSiguiente();
    }
  }, [mostrarSiguiente]);

  useEffect(() => {
    const conectarSSE = () => {
      const evtSource = new EventSource('/api/eventos-marcaje');
      evtRef.current  = evtSource;

      evtSource.onopen = () => setSseConectado(true);

      evtSource.onmessage = (event) => {
        let payload;
        try { payload = JSON.parse(event.data); }
        catch { return; }
        encolar(payload);
      };

      evtSource.onerror = () => {
        setSseConectado(false);
        evtSource.close();
        reconectRef.current = setTimeout(conectarSSE, 3000);
      };
    };

    conectarSSE();

    return () => {
      evtRef.current?.close();
      clearTimeout(reconectRef.current);
      clearTimeout(turnoRef.current);
    };
  }, [encolar]);

  const isNuevo   = deteccion?.ya_registrado === false;
  const pendientes = colaRef.current.length;

  return (
    <div className="max-w-lg mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500/20 to-cyan-500/20 flex items-center justify-center">
            <svg className="w-5 h-5 text-emerald-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
            </svg>
          </div>
          <div>
            <h2 className="text-xl font-semibold text-white">Marcaje en Vivo</h2>
            <p className="text-sm text-slate-500">Reconocimiento facial en tiempo real</p>
          </div>
        </div>
        <div className="flex items-center gap-3">
          {pendientes > 0 && (
            <span className="text-xs text-slate-400 bg-slate-800/50 px-3 py-1.5 rounded-full">
              +{pendientes} en espera
            </span>
          )}
          <span className={`flex items-center gap-2 text-xs px-3 py-1.5 rounded-full ${
            sseConectado ? 'bg-emerald-500/15 text-emerald-400' : 'bg-slate-800/50 text-slate-500'
          }`}>
            <span className={`w-2 h-2 rounded-full ${sseConectado ? 'bg-emerald-400 animate-pulse' : 'bg-slate-600'}`} />
            {sseConectado ? 'En vivo' : 'Reconectando…'}
          </span>
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="relative bg-gradient-to-br from-slate-900 to-slate-800">
          {deteccion ? (
            <div className="p-12 flex flex-col items-center justify-center min-h-80 animate-scale-in">
              <div className={`relative mb-6 ${
                isNuevo ? 'animate-pulse-glow' : ''
              }`}>
                <div className={`w-24 h-24 rounded-full border-4 flex items-center justify-center backdrop-blur-sm ${
                  isNuevo 
                    ? 'bg-emerald-500/20 border-emerald-500' 
                    : 'bg-amber-500/20 border-amber-500'
                }`}>
                  <svg className={`w-12 h-12 ${isNuevo ? 'text-emerald-400' : 'text-amber-400'}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                </div>
                {isNuevo && (
                  <span className="absolute -top-1 -right-1 w-6 h-6 bg-emerald-500 rounded-full flex items-center justify-center">
                    <span className="w-2 h-2 bg-white rounded-full animate-ping" />
                  </span>
                )}
              </div>

              <p className="text-3xl font-bold text-white mb-2">{deteccion.nombre}</p>
              <p className={`text-sm font-medium ${isNuevo ? 'text-emerald-400' : 'text-amber-400'}`}>
                {isNuevo ? 'Registro exitoso' : 'Ya registrado hoy'}
              </p>

              {deteccion.confianza > 0 && (
                <div className="mt-6 w-full max-w-[200px]">
                  <div className="flex justify-between text-xs text-slate-400 mb-2">
                    <span>Nivel de confianza</span>
                    <span>{deteccion.confianza}%</span>
                  </div>
                  <div className="h-2 bg-slate-700/50 rounded-full overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${
                        deteccion.confianza >= 90 
                          ? 'bg-gradient-to-r from-emerald-400 to-emerald-500' 
                          : deteccion.confianza >= 70 
                            ? 'bg-gradient-to-r from-amber-400 to-amber-500'
                            : 'bg-gradient-to-r from-red-400 to-red-500'
                      }`}
                      style={{ width: `${deteccion.confianza}%` }}
                    />
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="p-12 flex flex-col items-center justify-center min-h-80 text-center">
              <div className="relative mb-6">
                <div className="w-20 h-20 rounded-full bg-slate-800/50 flex items-center justify-center">
                  <svg className="w-10 h-10 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                  </svg>
                </div>
                <div className="absolute inset-0 w-20 h-20 rounded-full border-2 border-dashed border-slate-700 animate-pulse" />
              </div>
              <p className="text-slate-400 text-base font-medium">Esperando detección...</p>
              <p className="text-slate-600 text-sm mt-1">Posiciona el rostro frente a la cámara</p>
            </div>
          )}
        </div>
      </div>

      <div className="card p-4 flex items-center gap-4">
        <div className="w-10 h-10 rounded-lg bg-cyan-500/10 flex items-center justify-center flex-shrink-0">
          <svg className="w-5 h-5 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <p className="text-slate-400 text-sm">
          El sistema detecta rostros automáticamente. Asegúrate de que haya buena iluminación.
        </p>
      </div>
    </div>
  );
}

export default Marcaje;