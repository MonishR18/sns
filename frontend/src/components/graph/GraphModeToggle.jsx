import clsx from 'clsx';

const modes = [
  { id: 'network', label: 'Network' },
  { id: 'propagation', label: 'Propagation' },
  { id: 'communities', label: 'Communities' },
  { id: 'influential', label: 'Influential' },
];

export const GraphModeToggle = ({ mode, onChange }) => (
  <div
    className="flex rounded-lg p-1 gap-1"
    style={{ background: '#1f2937', border: '1px solid #374151' }}
  >
    {modes.map((m) => (
      <button
        key={m.id}
        onClick={() => onChange(m.id)}
        className={clsx(
          'px-3 py-1.5 rounded-md text-xs font-medium transition-all duration-200',
          mode === m.id
            ? 'text-white'
            : 'text-gray-400 hover:text-gray-200'
        )}
        style={
          mode === m.id
            ? { background: '#6366f1', boxShadow: '0 0 10px #6366f140' }
            : {}
        }
      >
        {m.label}
      </button>
    ))}
  </div>
);

export default GraphModeToggle;
