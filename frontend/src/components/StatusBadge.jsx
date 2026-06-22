function StatusBadge({ label, status, type = 'default' }) {
  const statusConfig = {
    ok: {
      bg: 'bg-emerald-500',
      text: 'text-emerald-400',
      label: type === 'mode' ? 'Activo' : 'Conectada'
    },
    warn: {
      bg: 'bg-amber-500',
      text: 'text-amber-400',
      label: type === 'mode' ? 'Pausado' : 'Advertencia'
    },
    error: {
      bg: 'bg-red-500',
      text: 'text-red-400',
      label: type === 'mode' ? 'Inactivo' : 'Sin señal'
    },
    default: {
      bg: 'bg-slate-500',
      text: 'text-slate-400',
      label: 'Desconocido'
    },
  };

  const config = statusConfig[status] || statusConfig.default;

  return (
    <div className="flex items-center gap-3 text-sm">
      <span className={`w-2.5 h-2.5 rounded-full ${config.bg} ${
        status === 'ok' ? 'animate-pulse' : ''
      }`}></span>
      <span className="text-slate-400">{label}:</span>
      <span className={`font-medium ${config.text}`}>
        {config.label}
      </span>
    </div>
  );
}

export default StatusBadge;
