import { useState } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
  RadarChart, Radar, PolarGrid, PolarAngleAxis, PolarRadiusAxis,
} from 'recharts';
import useSimulationStore from '../../store/simulationStore';
import { AGE_GROUP_COLORS } from '../../data/ageGroups';

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload?.length) {
    return (
      <div
        className="rounded-lg px-3 py-2 text-xs"
        style={{ background: '#1f2937', border: '1px solid #374151', color: '#f9fafb' }}
      >
        <p className="font-medium mb-1">{label}</p>
        {payload.map((p) => (
          <p key={p.name} style={{ color: p.color || '#9ca3af' }}>
            {p.name}: {typeof p.value === 'number' ? p.value.toFixed(2) : p.value}
          </p>
        ))}
      </div>
    );
  }
  return null;
};

export const AgeGroupChart = () => {
  const [tab, setTab] = useState('bar');
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  // D3 fix: use demographic_comparison (canonical key), not age_group_stats
  const ags = simulationResult?.demographic_comparison;

  if (!ags || Object.keys(ags).length === 0) {
    return (
      <div className="flex items-center justify-center h-32">
        <p className="text-sm" style={{ color: '#6b7280' }}>No demographic data yet</p>
      </div>
    );
  }

  const barData = Object.entries(ags).map(([group, stats]) => ({
    group,
    'Reach %': +(stats.reach_rate * 100).toFixed(2),
    color: AGE_GROUP_COLORS[group] || '#6366f1',
  }));

  const radarData = ['Reach %', 'Activity'].map((metric) => {
    const point = { metric };
    Object.entries(ags).forEach(([group, stats]) => {
      point[group] = +(
        metric === 'Reach %'
          ? (stats.reach_rate || 0) * 100
          : (stats.avg_activation_round
              ? Math.max(0, 100 - stats.avg_activation_round * 10)
              : 50)
      ).toFixed(1);
    });
    return point;
  });

  return (
    <div>
      <p className="text-[10px] text-amber-400/70 mb-2 italic">
        Simulation assumption — age affinity values are project-defined parameters.
      </p>
      {/* Tab switcher */}
      <div className="flex gap-1 mb-3">
        {['bar', 'radar'].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className="px-3 py-1 rounded-md text-xs font-medium transition-all"
            style={
              tab === t
                ? { background: '#6366f1', color: '#fff' }
                : { background: '#1f2937', color: '#9ca3af', border: '1px solid #374151' }
            }
          >
            {t === 'bar' ? 'Bar Chart' : 'Radar Chart'}
          </button>
        ))}
      </div>

      {tab === 'bar' && (
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={barData} layout="vertical" margin={{ left: 10, right: 10 }}>
            <XAxis
              type="number"
              domain={[0, 100]}
              tick={{ fill: '#9ca3af', fontSize: 10 }}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              type="category"
              dataKey="group"
              tick={{ fill: '#9ca3af', fontSize: 10 }}
              tickLine={false}
              axisLine={false}
              width={40}
            />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="Reach %" radius={[0, 4, 4, 0]}>
              {barData.map((entry) => (
                <Cell key={entry.group} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}

      {tab === 'radar' && (
        <ResponsiveContainer width="100%" height={220}>
          <RadarChart data={radarData}>
            <PolarGrid stroke="#374151" />
            <PolarAngleAxis dataKey="metric" tick={{ fill: '#9ca3af', fontSize: 10 }} />
            <PolarRadiusAxis
              angle={30}
              domain={[0, 100]}
              tick={{ fill: '#9ca3af', fontSize: 9 }}
            />
            {Object.keys(ags).map((group) => (
              <Radar
                key={group}
                name={group}
                dataKey={group}
                stroke={AGE_GROUP_COLORS[group] || '#6366f1'}
                fill={AGE_GROUP_COLORS[group] || '#6366f1'}
                fillOpacity={0.15}
                strokeWidth={1.5}
              />
            ))}
            <Tooltip content={<CustomTooltip />} />
          </RadarChart>
        </ResponsiveContainer>
      )}

      {/* Legend */}
      <div className="flex flex-wrap gap-2 mt-2">
        {Object.entries(AGE_GROUP_COLORS).map(([group, color]) => (
          <div key={group} className="flex items-center gap-1">
            <div className="w-2 h-2 rounded-full" style={{ background: color }} />
            <span className="text-xs" style={{ color: '#9ca3af' }}>{group}</span>
          </div>
        ))}
      </div>
    </div>
  );
};

export default AgeGroupChart;
