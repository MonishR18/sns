import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts';
import useSimulationStore from '../../store/simulationStore';

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload?.length) {
    return (
      <div
        className="rounded-lg px-3 py-2 text-xs"
        style={{ background: '#1f2937', border: '1px solid #374151', color: '#f9fafb' }}
      >
        <p>Degree: {label}</p>
        <p style={{ color: '#6366f1' }}>Count: {payload[0]?.value}</p>
      </div>
    );
  }
  return null;
};

export const DegreeDistribution = () => {
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  // D3 fix: use network_metrics.degree_distribution (canonical), not top-level degree_distribution
  const rawData = simulationResult?.network_metrics?.degree_distribution;

  if (!rawData) {
    return (
      <div className="flex items-center justify-center h-32">
        <p className="text-sm" style={{ color: '#6b7280' }}>No degree data yet</p>
      </div>
    );
  }

  // Convert to array of {degree, count}
  const data = Array.isArray(rawData)
    ? rawData
    : Object.entries(rawData).map(([degree, count]) => ({
        degree: Number(degree),
        count: Number(count),
      }));

  const sortedData = [...data].sort((a, b) => a.degree - b.degree);

  return (
    <div>
      <div className="flex items-center justify-between mb-2">
        <p className="text-xs font-medium" style={{ color: '#9ca3af' }}>
          DEGREE DISTRIBUTION
        </p>
        <span
          className="text-xs px-2 py-0.5 rounded"
          style={{ background: '#1f2937', color: '#6b7280', border: '1px solid #374151' }}
        >
          Power-law scale
        </span>
      </div>
      <ResponsiveContainer width="100%" height={160}>
        <LineChart data={sortedData} margin={{ left: 0, right: 8, top: 4, bottom: 4 }}>
          <CartesianGrid stroke="#1f2937" strokeDasharray="3 3" />
          <XAxis
            dataKey="degree"
            tick={{ fill: '#9ca3af', fontSize: 9 }}
            tickLine={false}
            axisLine={false}
            label={{ value: 'Degree k', fill: '#6b7280', fontSize: 9, position: 'insideBottom', offset: -2 }}
          />
          <YAxis
            tick={{ fill: '#9ca3af', fontSize: 9 }}
            tickLine={false}
            axisLine={false}
            label={{ value: 'Count', fill: '#6b7280', fontSize: 9, angle: -90, position: 'insideLeft' }}
          />
          <Tooltip content={<CustomTooltip />} />
          <Line
            type="monotone"
            dataKey="count"
            stroke="#6366f1"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#6366f1' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default DegreeDistribution;
