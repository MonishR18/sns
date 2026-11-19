import useSimulationStore from '../../store/simulationStore';
import Badge from '../ui/Badge';
import { api } from '../../api/client';
import { TrendingUp, Users, Layers, Hash, AlertCircle, Download, FileSpreadsheet, FileJson } from 'lucide-react';

const ScoreGauge = ({ score, classification }) => {
  const radius = 54;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;

  const classColors = {
    Low: '#9ca3af',
    Medium: '#f59e0b',
    High: '#6366f1',
    'Very High': '#10b981',
  };
  const color = classColors[classification] || '#6366f1';

  return (
    <div className="flex flex-col items-center">
      <div className="relative" style={{ width: 140, height: 140 }}>
        <svg width="140" height="140" style={{ transform: 'rotate(-90deg)' }}>
          {/* Track */}
          <circle
            cx="70" cy="70" r={radius}
            fill="none"
            stroke="#1f2937"
            strokeWidth="10"
          />
          {/* Progress */}
          <circle
            cx="70" cy="70" r={radius}
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 1s ease', filter: `drop-shadow(0 0 6px ${color}80)` }}
          />
        </svg>
        <div
          className="absolute inset-0 flex flex-col items-center justify-center"
          style={{ transform: 'none' }}
        >
          <span className="text-3xl font-bold" style={{ color: '#f9fafb', lineHeight: 1 }}>
            {score?.toFixed(0) ?? '—'}
          </span>
          <span className="text-xs mt-1" style={{ color: '#9ca3af' }}>/ 100</span>
        </div>
      </div>

      {/* Classification badge */}
      <Badge
        variant={
          classification === 'Very High'
            ? 'success'
            : classification === 'High'
            ? 'primary'
            : classification === 'Medium'
            ? 'warning'
            : 'neutral'
        }
        className="mt-2 px-4 py-1 text-sm"
      >
        {classification || 'N/A'} Virality
      </Badge>
    </div>
  );
};

const ComponentBar = ({ label, value, color }) => (
  <div className="mb-2.5">
    <div className="flex justify-between text-xs mb-1">
      <span style={{ color: '#9ca3af' }}>{label}</span>
      <span style={{ color: '#f9fafb' }}>{value?.toFixed(1) ?? 0}%</span>
    </div>
    <div className="w-full h-2 rounded-full" style={{ background: '#1f2937' }}>
      <div
        className="h-2 rounded-full transition-all duration-700"
        style={{
          width: `${Math.min(100, value || 0)}%`,
          background: color,
          boxShadow: `0 0 6px ${color}60`,
        }}
      />
    </div>
  </div>
);

export const ViralityScore = () => {
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  if (!simulationResult) {
    return (
      <div className="flex items-center justify-center h-32">
        <p className="text-sm" style={{ color: '#6b7280' }}>Run a simulation to see results</p>
      </div>
    );
  }

  const vs = simulationResult.virality_result || {};
  const score = vs.score ?? 0;
  const scoreStd = vs.score_std;
  const scoreMin = vs.score_min;
  const scoreMax = vs.score_max;
  const classification = vs.classification || 'Low';
  const scoringNote = vs.scoring_config_note || simulationResult.scoring_config?.note || '';

  const components = vs.components || {};
  const reachVal = (components.reach ?? 0) * 100;
  const velocityVal = (components.velocity ?? 0) * 100;
  const commVal = (components.community_coverage ?? 0) * 100;
  const depthVal = (components.cascade_depth ?? 0) * 100;

  const simSummary = simulationResult.simulation_summary || {};
  const bestRun = simulationResult.best_run || {};
  const nNodes = simulationResult.network_metrics?.n_nodes || 500;
  const meanActivated = simSummary.mean_activated ?? bestRun.total_activated ?? 0;
  const stdActivated = simSummary.std_activated ?? 0;
  const expectedReachPct = nNodes > 0 ? (meanActivated / nNodes) * 100 : 0;
  const propRounds = bestRun.n_rounds ?? 0;
  const commsCount = simulationResult.network_metrics?.n_communities || 0;
  const commsHit = commsCount > 0
    ? `${Math.round((commVal / 100) * commsCount)} / ${commsCount}`
    : '—';
  const seedsUsed = bestRun.seed_nodes?.length || simSummary.n_seeds || 5;

  return (
    <div className="space-y-4">
      {/* Gauge */}
      <div className="flex justify-center py-2">
        <ScoreGauge
          score={Number(score) || 0}
          classification={classification}
        />
      </div>

      {/* Mean ± Std across runs (D8 fix) */}
      {scoreStd !== undefined && (
        <div
          className="rounded-lg px-3 py-2 text-center text-xs"
          style={{ background: '#1f2937', border: '1px solid #374151' }}
        >
          <span style={{ color: '#9ca3af' }}>Across {simSummary.n_runs ?? 5} runs: </span>
          <span className="font-mono font-semibold" style={{ color: '#f9fafb' }}>
            {score.toFixed(1)} ± {scoreStd.toFixed(1)}
          </span>
          {scoreMin !== undefined && scoreMax !== undefined && (
            <span style={{ color: '#6b7280' }}>
              {' '}[{scoreMin.toFixed(1)}, {scoreMax.toFixed(1)}]
            </span>
          )}
        </div>
      )}

      {/* Component breakdown */}
      <div
        className="rounded-lg p-3"
        style={{ background: '#1f2937', border: '1px solid #374151' }}
      >
        <p className="text-xs font-medium mb-2.5" style={{ color: '#9ca3af' }}>
          SCORE BREAKDOWN
        </p>
        <ComponentBar label="Reach (45%)" value={reachVal} color="#6366f1" />
        <ComponentBar label="Velocity (20%)" value={velocityVal} color="#8b5cf6" />
        <ComponentBar label="Community Coverage (20%)" value={commVal} color="#06b6d4" />
        <ComponentBar label="Cascade Depth (15%)" value={depthVal} color="#10b981" />
        {scoringNote && (
          <p className="text-[10px] italic mt-2" style={{ color: '#6b7280' }}>
            ⚠ {scoringNote}
          </p>
        )}
      </div>

      {/* Key stats */}
      <div className="grid grid-cols-2 gap-2">
        {[
          {
            icon: <TrendingUp size={14} style={{ color: '#6366f1' }} />,
            label: 'Mean Reach',
            value: `${expectedReachPct.toFixed(1)}% ± ${((stdActivated / nNodes) * 100).toFixed(1)}%`,
          },
          {
            icon: <Hash size={14} style={{ color: '#8b5cf6' }} />,
            label: 'Prop. Rounds',
            value: propRounds > 0 ? `${propRounds}` : '1',
          },
          {
            icon: <Layers size={14} style={{ color: '#06b6d4' }} />,
            label: 'Communities Hit',
            value: commsHit,
          },
          {
            icon: <Users size={14} style={{ color: '#10b981' }} />,
            label: 'Seeds Used',
            value: `${seedsUsed}`,
          },
        ].map(({ icon, label, value }) => (
          <div
            key={label}
            className="rounded-lg p-2.5"
            style={{ background: '#1f2937', border: '1px solid #374151' }}
          >
            <div className="flex items-center gap-1.5 mb-1">
              {icon}
              <span className="text-xs" style={{ color: '#9ca3af' }}>{label}</span>
            </div>
            <span className="text-sm font-semibold font-mono" style={{ color: '#f9fafb' }}>
              {value}
            </span>
          </div>
        ))}
      </div>

      {/* Export Section */}
      {simulationResult.run_id && (
        <div
          className="rounded-lg p-2.5 flex items-center justify-between"
          style={{ background: '#111827', border: '1px solid #374151' }}
        >
          <div className="flex items-center gap-1.5 text-xs text-gray-300">
            <Download size={14} className="text-indigo-400" />
            <span className="font-medium">Export Run:</span>
          </div>
          <div className="flex items-center gap-2">
            <a
              href={api.exportRunUrl(simulationResult.run_id, 'json')}
              download
              target="_blank"
              rel="noreferrer"
              className="px-2.5 py-1 rounded bg-indigo-950/60 hover:bg-indigo-900 border border-indigo-700/60 text-indigo-300 text-[11px] font-mono flex items-center gap-1 transition-colors"
            >
              <FileJson size={12} />
              JSON
            </a>
            <a
              href={api.exportRunUrl(simulationResult.run_id, 'csv')}
              download
              target="_blank"
              rel="noreferrer"
              className="px-2.5 py-1 rounded bg-emerald-950/60 hover:bg-emerald-900 border border-emerald-700/60 text-emerald-300 text-[11px] font-mono flex items-center gap-1 transition-colors"
            >
              <FileSpreadsheet size={12} />
              CSV
            </a>
          </div>
        </div>
      )}

      {/* Disclaimer */}
      <div
        className="rounded-lg px-3 py-2 flex items-start gap-2 text-xs"
        style={{ background: '#78350f20', border: '1px solid #78350f40', color: '#fbbf24' }}
      >
        <AlertCircle size={12} className="shrink-0 mt-0.5" />
        <span>
          Synthetic users are not real individuals. Demographic preferences are simulation assumptions.
          Profiles are illustrative models, not replicas of platform algorithms.
          Results are not real-world virality guarantees.
        </span>
      </div>
    </div>
  );
};

export default ViralityScore;
