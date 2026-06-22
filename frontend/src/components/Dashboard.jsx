import { useState, useEffect, useCallback } from 'react';
import StatusBadge from './StatusBadge';

function Toast({ message, type, onClose }) {
  useEffect(() => {
    const timer = setTimeout(onClose, 3000);
    return () => clearTimeout(timer);
  }, [onClose]);

  const styles = {
    success: 'bg-emerald-500/95 text-white border border-emerald-400/30',
    error: 'bg-red-500/95 text-white border border-red-400/30',
    info: 'bg-cyan-500/95 text-white border border-cyan-400/30',
  };

  return (
    <div className={`fixed bottom-6 right-6 px-5 py-3 rounded-xl shadow-2xl ${styles[type]} z-50 flex items-center gap-4 animate-slide-up`}>
      <span className="text-sm font-medium">{message}</span>
      <button onClick={onClose} className="opacity-70 hover:opacity-100 transition-opacity text-lg leading-none">×</button>
    </div>
  );
}

function Dashboard() {
  const [estado, setEstado] = useState({ camara_ok: false, marcaje: 'activo', personas: 0 });
  const [reportes, setReportes] = useState({ registros: [], total_hoy: 0, total_semana: 0, total_personas: 0 });
  const [loading, setLoading] = useState(true);
  const [tiempoApi, setTiempoApi] = useState(null);
  const [toast, setToast] = useState(null);
  const [eliminando, setEliminando] = useState(null);

  useEffect(() => {
    cargarDatos();
    const interval = setInterval(cargarDatos, 5000);
    return () => clearInterval(interval);
  }, []);

  const showToast = useCallback((message, type = 'info') => {
    setToast({ message, type });
  }, []);

  const cargarDatos = async () => {
    const t0 = performance.now();
    try {
      const [resEstado, resReportes] = await Promise.all([
        fetch('/api/estado'),
        fetch('/api/reportes')
      ]);
      const dataEstado = await resEstado.json();
      const dataReportes = await resReportes.json();
      setEstado(dataEstado);
      setReportes(dataReportes);
      setLoading(false);
      setTiempoApi(Math.round(performance.now() - t0));
    } catch (err) {
      console.error('Error al cargar datos:', err);
      setLoading(false);
      setTiempoApi(Math.round(performance.now() - t0));
    }
  };

  const eliminarRegistro = async (id) => {
    if (!confirm('¿Eliminar este registro?')) return;
    
    setEliminando(id);
    try {
      const res = await fetch(`/api/registros/${id}`, { method: 'DELETE' });
      const data = await res.json();
      
      if (data.ok) {
        setReportes(prev => ({
          ...prev,
          registros: prev.registros.filter(r => r.id !== id),
          total_hoy: prev.total_hoy > 0 ? prev.total_hoy - 1 : 0,
          total_semana: prev.total_semana > 0 ? prev.total_semana - 1 : 0,
        }));
        showToast('Registro eliminado', 'success');
      }
    } catch (err) {
      console.error('Error al eliminar:', err);
      showToast('Error al eliminar', 'error');
    } finally {
      setEliminando(null);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="flex flex-col items-center gap-4">
          <div className="w-12 h-12 border-4 border-cyan-500/30 border-t-cyan-500 rounded-full animate-spin" />
          <span className="text-slate-400">Cargando datos...</span>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {toast && <Toast {...toast} onClose={() => setToast(null)} />}
      
      <div className="card p-6">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/20 to-indigo-500/20 flex items-center justify-center">
              <svg className="w-5 h-5 text-cyan-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
              </svg>
            </div>
            <div>
              <h2 className="text-xl font-semibold text-white">Estado del Sistema</h2>
              <p className="text-sm text-slate-500">Monitoreo en tiempo real</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-xs text-slate-500 bg-slate-800/50 px-3 py-1.5 rounded-full">
              API: {tiempoApi !== null ? `${tiempoApi}ms` : '...'}
            </span>
            <div className={`px-4 py-2 rounded-full text-sm font-medium ${
              estado.marcaje === 'activo' 
                ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                : 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
            }`}>
              <span className="flex items-center gap-2">
                <span className={`w-2 h-2 rounded-full ${estado.marcaje === 'activo' ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
                Marcaje {estado.marcaje === 'activo' ? 'Activo' : 'Pausado'}
              </span>
            </div>
          </div>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-700/50">
            <StatusBadge 
              label="Cámara" 
              status={estado.camara_ok ? 'ok' : 'error'} 
            />
          </div>
          <div className="bg-slate-900/50 rounded-xl p-4 border border-slate-700/50">
            <StatusBadge 
              label="Marcaje" 
              status={estado.marcaje === 'activo' ? 'ok' : 'warn'}
              type="mode"
            />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card p-6 text-center group hover:border-cyan-500/30">
          <div className="stat-value">{reportes.total_hoy}</div>
          <div className="text-xs text-slate-500 uppercase tracking-wider mt-2">Registros hoy</div>
          <div className="mt-3 h-1 w-12 mx-auto bg-gradient-to-r from-cyan-500 to-indigo-500 rounded-full opacity-0 group-hover:opacity-100 transition-opacity" />
        </div>
        <div className="card p-6 text-center group hover:border-indigo-500/30">
          <div className="stat-value">{reportes.total_semana}</div>
          <div className="text-xs text-slate-500 uppercase tracking-wider mt-2">Esta semana</div>
          <div className="mt-3 h-1 w-12 mx-auto bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full opacity-0 group-hover:opacity-100 transition-opacity" />
        </div>
        <div className="card p-6 text-center group hover:border-purple-500/30">
          <div className="stat-value">{reportes.total_personas}</div>
          <div className="text-xs text-slate-500 uppercase tracking-wider mt-2">Personas registradas</div>
          <div className="mt-3 h-1 w-12 mx-auto bg-gradient-to-r from-purple-500 to-pink-500 rounded-full opacity-0 group-hover:opacity-100 transition-opacity" />
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-700/50 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <svg className="w-5 h-5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
            <h2 className="text-lg font-semibold text-white">Últimos Registros</h2>
          </div>
          <span className="text-xs text-slate-500 bg-slate-800/50 px-3 py-1 rounded-full">
            {reportes.registros.length} registros
          </span>
        </div>
        
        {reportes.registros.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-slate-900/30">
                <tr>
                  <th className="text-left px-6 py-3 text-slate-400 font-medium text-xs">Nombre</th>
                  <th className="text-left px-6 py-3 text-slate-400 font-medium text-xs">Fecha</th>
                  <th className="text-left px-6 py-3 text-slate-400 font-medium text-xs">Hora</th>
                  <th className="text-left px-6 py-3 text-slate-400 font-medium text-xs">Estado</th>
                  <th className="text-left px-6 py-3 text-slate-400 font-medium text-xs">Acciones</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-700/30">
                {reportes.registros.slice(0, 10).map((reg, i) => (
                  <tr key={i} className="hover:bg-slate-800/30 transition-colors">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-cyan-500 to-indigo-500 flex items-center justify-center text-xs font-semibold text-white">
                          {reg.nombre.charAt(0).toUpperCase()}
                        </div>
                        <span className="text-white font-medium">{reg.nombre}</span>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-slate-400">{reg.fecha}</td>
                    <td className="px-6 py-4 text-slate-400">{reg.hora}</td>
                    <td className="px-6 py-4">
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-emerald-500/15 text-emerald-400 text-xs font-medium rounded-full">
                        <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                        Presente
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <button
                        onClick={() => eliminarRegistro(reg.id)}
                        disabled={eliminando === reg.id}
                        className="text-red-400/70 hover:text-red-400 disabled:opacity-50 text-xs font-medium transition-colors"
                      >
                        {eliminando === reg.id ? 'Eliminando...' : 'Eliminar'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="px-6 py-16 text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-slate-800/50 flex items-center justify-center">
              <svg className="w-8 h-8 text-slate-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
            </div>
            <p className="text-slate-500">No hay registros de asistencia aún</p>
          </div>
        )}
      </div>
    </div>
  );
}

export default Dashboard;
