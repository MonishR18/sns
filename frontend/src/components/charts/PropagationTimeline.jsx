import {
  XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
  ComposedChart, Line, Bar,
} from 'recharts';
import useSimulationStore from '../../store/simulationStore';

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload?.length) {
    return (
      <div
        className="rounded-lg px-3 py-2 text-xs"
        style={{ background: '#1f2937', border: '1px solid #374151', color: '#f9fafb' }}
      >
        <p>Round {label}</p>
        {payload.map((p) => (
          <p key={p.name} style={{ color: p.color || '#9ca3af' }}>
            {p.name}: {p.value?.toLocaleString()}
          </p>
        ))}
      </div>
    );
  }
  return null;
};

export const PropagationTimeline = () => {
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  // D3/D4 fix: propagation_history[].count (not array of arrays)
  if (!simulationResult?.propagation_history) {
    return (
      <div className="flex items-center justify-center h-32">
        <p className="text-sm" style={{ color: '#6b7280' }}>No propagation data yet</p>
      </div>
    );
  }

  const history = simulationResult.propagation_history;

  // Build cumulative reach data cleanly
  const totalNodes = simulationResult.network_metrics?.n_nodes || 1;
  const data = [];
  let runningTotal = 0;
  for (let i = 0; i < history.length; i++) {
    const record = history[i];
    const count = typeof record === 'object' ? (record.count ?? 0) : (record || 0);
    runningTotal += count;
    data.push({
      round: typeof record === 'object' ? record.round : i,
      'New Activations': count,
      'Cumulative Reach %': +((runningTotal / totalNodes) * 100).toFixed(2),
    });
  }

  if (data.length === 0) {
    return (
      <div className="flex items-center justify-center h-32">
        <p className="text-sm" style={{ color: '#6b7280' }}>No propagation rounds data</p>
      </div>
    );
  }

  return (
    <div>
      <p className="text-xs font-medium mb-2" style={{ color: '#9ca3af' }}>
        PROPAGATION TIMELINE
      </p>
      <ResponsiveContainer width="100%" height={160}>
        <ComposedChart data={data} margin={{ left: 0, right: 8, top: 4, bottom: 4 }}>
          <defs>
            <linearGradient id="propGradient" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
          <XAxis
            dataKey="round"
            tick={{ fill: '#9ca3af', fontSize: 9 }}
            tickLine={false}
            axisLine={false}
            label={{ value: 'Round', fill: '#6b7280', fontSize: 9, position: 'insideBottom', offset: -2 }}
          />
          <YAxis
            yAxisId="left"
            tick={{ fill: '#9ca3af', fontSize: 9 }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            yAxisId="right"
            orientation="right"
            domain={[0, 100]}
            tick={{ fill: '#10b981', fontSize: 9 }}
            tickLine={false}
            axisLine={false}
            tickFormatter={(v) => `${v}%`}
          />
          <Tooltip content={<CustomTooltip />} />
          <Bar
            yAxisId="left"
            dataKey="New Activations"
            fill="#6366f1"
            fillOpacity={0.7}
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="Cumulative Reach %"
            stroke="#10b981"
            strokeWidth={2}
            dot={false}
          />
        </ComposedChart>
      </ResponsiveContainer>
      <div className="flex gap-3 mt-1 text-[10px]">
        <span className="flex items-center gap-1" style={{ color: '#6366f1' }}>
          <span className="w-2 h-2 rounded-sm inline-block" style={{ background: '#6366f1' }} />
          New activations
        </span>
        <span className="flex items-center gap-1" style={{ color: '#10b981' }}>
          <span className="w-2 h-0.5 inline-block" style={{ background: '#10b981' }} />
          Cumulative reach %
        </span>
      </div>
    </div>
  );
};

export default PropagationTimeline;
