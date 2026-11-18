import {
  AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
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
        <p style={{ color: '#6366f1' }}>Newly activated: {payload[0]?.value}</p>
      </div>
    );
  }
  return null;
};

export const PropagationTimeline = () => {
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  if (!simulationResult?.propagation_history && !simulationResult?.simulation_stats?.propagation_per_round) {
    return (
      <div className="flex items-center justify-center h-32">
        <p className="text-sm" style={{ color: '#6b7280' }}>No propagation data yet</p>
      </div>
    );
  }

  // Build per-round activation data
  let data = [];
  const history = simulationResult.propagation_history;
  if (history && Array.isArray(history)) {
    // history is array of arrays (nodes activated per round)
    data = history.map((round, idx) => ({
      round: idx,
      activated: Array.isArray(round) ? round.length : (round || 0),
    }));
  } else {
    const perRound = simulationResult.simulation_stats?.propagation_per_round;
    if (Array.isArray(perRound)) {
      data = perRound.map((val, idx) => ({ round: idx, activated: val }));
    }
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
        <AreaChart data={data} margin={{ left: 0, right: 8, top: 4, bottom: 4 }}>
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
            tick={{ fill: '#9ca3af', fontSize: 9 }}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="activated"
            stroke="#6366f1"
            fill="url(#propGradient)"
            strokeWidth={2}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
};

export default PropagationTimeline;
