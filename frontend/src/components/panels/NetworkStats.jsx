import useSimulationStore from '../../store/simulationStore';

const StatCard = ({ label, value, unit }) => (
  <div
    className="rounded-lg p-2.5"
    style={{ background: '#1f2937', border: '1px solid #374151' }}
  >
    <p className="text-xs mb-1" style={{ color: '#9ca3af' }}>{label}</p>
    <div className="flex items-baseline gap-1">
      <span className="text-lg font-bold font-mono" style={{ color: '#f9fafb' }}>
        {value ?? '—'}
      </span>
      {unit && (
        <span className="text-xs" style={{ color: '#6b7280' }}>{unit}</span>
      )}
    </div>
  </div>
);

export const NetworkStats = () => {
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  // D3 fix: use network_metrics (canonical key), not network_stats
  if (!simulationResult?.network_metrics) {
    return (
      <div className="flex items-center justify-center h-24">
        <p className="text-sm" style={{ color: '#6b7280' }}>No network data yet</p>
      </div>
    );
  }

  const ns = simulationResult.network_metrics;

  const stats = [
    { label: 'Nodes', value: ns.n_nodes?.toLocaleString() },
    { label: 'Edges', value: ns.n_edges?.toLocaleString() },
    { label: 'Avg Degree', value: ns.avg_degree?.toFixed(2) },
    { label: 'Density', value: ns.density?.toFixed(5) },
    // D3 fix: use avg_clustering (canonical), not clustering_coefficient
    { label: 'Clustering', value: ns.avg_clustering?.toFixed(4) },
    { label: 'Modularity', value: ns.modularity?.toFixed(4) },
    // D3 fix: use n_communities from network_metrics
    { label: 'Communities', value: ns.n_communities ?? '—' },
    { label: 'Diameter', value: ns.diameter ?? 'N/A' },
  ];

  return (
    <div>
      <div className="grid grid-cols-2 gap-2">
        {stats.map((s) => (
          <StatCard key={s.label} {...s} />
        ))}
      </div>
      {simulationResult.network_data?.sampled && (
        <div
          className="mt-2 px-2 py-1 rounded text-xs"
          style={{ background: '#7c3aed20', color: '#a78bfa', border: '1px solid #7c3aed40' }}
        >
          ⚠ Graph displayed is a sampled subgraph (
          {simulationResult.network_data.sampling_info?.shown_nodes} of{' '}
          {simulationResult.network_data.sampling_info?.total_nodes} nodes).
          All metrics computed on the full network.
        </div>
      )}
    </div>
  );
};

export default NetworkStats;
