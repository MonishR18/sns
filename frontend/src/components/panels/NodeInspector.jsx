import useSimulationStore from '../../store/simulationStore';
import Badge from '../ui/Badge';
import { AGE_GROUP_COLORS } from '../../data/ageGroups';
import { User, Users, Star, Radio } from 'lucide-react';

const ProgressBar = ({ value, color }) => (
  <div className="w-full h-1.5 rounded-full" style={{ background: '#374151' }}>
    <div
      className="h-1.5 rounded-full transition-all duration-500"
      style={{ width: `${Math.min(100, value * 100)}%`, background: color }}
    />
  </div>
);

export const NodeInspector = () => {
  const selectedNode = useSimulationStore((s) => s.selectedNode);
  const simulationResult = useSimulationStore((s) => s.simulationResult);

  if (!selectedNode) {
    return (
      <div className="flex flex-col items-center justify-center h-full py-12 text-center px-4">
        <div
          className="w-12 h-12 rounded-full flex items-center justify-center mb-3"
          style={{ background: '#1f2937' }}
        >
          <User size={20} style={{ color: '#4b5563' }} />
        </div>
        <p className="text-sm" style={{ color: '#6b7280' }}>
          Click any node in the graph to inspect it
        </p>
      </div>
    );
  }

  if (selectedNode.type && selectedNode.type !== 'user') {
    return (
      <div className="p-3 space-y-3">
        <div
          className="rounded-lg p-3"
          style={{ background: '#1f2937', border: '1px solid #374151' }}
        >
          <div className="flex items-center justify-between mb-2">
            <span className="font-mono text-sm font-medium" style={{ color: '#f9fafb' }}>
              {selectedNode.label || selectedNode.id}
            </span>
            <Badge variant="primary">{selectedNode.type}</Badge>
          </div>
          {selectedNode.category && (
            <p className="text-xs text-gray-400">Category: {selectedNode.category}</p>
          )}
          {selectedNode.type === 'community' && (
            <p className="text-xs text-gray-400 mt-1">
              Size: {selectedNode.size ?? '—'} • Reach: {((selectedNode.reach_rate || 0) * 100).toFixed(1)}%
            </p>
          )}
          {selectedNode.type === 'content' && (
            <p className="text-xs text-gray-400 mt-1">
              Appeal factor: {((selectedNode.appeal_factor || 0) * 100).toFixed(0)}%
            </p>
          )}
        </div>
      </div>
    );
  }

  const ageColor = AGE_GROUP_COLORS[selectedNode.age_group] || '#6366f1';
  const isActivated = selectedNode.activated || selectedNode.activation_round >= 0;

  const similarNodes = simulationResult?.node2vec_data?.similar_nodes?.[String(selectedNode.id)] || [];
  const allNodes = simulationResult?.network_data?.nodes || [];
  const childrenCount = allNodes.filter(
    (n) => n.activated_by !== null && n.activated_by !== undefined && String(n.activated_by) === String(selectedNode.id)
  ).length;

  return (
    <div className="p-3 space-y-3">
      {/* Header */}
      <div
        className="rounded-lg p-3"
        style={{ background: '#1f2937', border: '1px solid #374151' }}
      >
        <div className="flex items-center justify-between mb-2">
          <span className="font-mono text-sm font-medium" style={{ color: '#f9fafb' }}>
            Node #{selectedNode.id}
          </span>
          <div className="flex gap-1">
            {selectedNode.is_seed && <Badge variant="warning">Seed</Badge>}
            {isActivated && <Badge variant="success">Activated</Badge>}
            {!isActivated && !selectedNode.is_seed && (
              <Badge variant="neutral">Inactive</Badge>
            )}
          </div>
        </div>
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 rounded-full" style={{ background: ageColor }} />
          <span className="text-xs" style={{ color: '#9ca3af' }}>
            Age group: {selectedNode.age_group}
          </span>
        </div>
      </div>

      {/* Activation info */}
      {isActivated && (
        <div
          className="rounded-lg p-2.5 space-y-1"
          style={{ background: '#10b98115', border: '1px solid #10b98130' }}
        >
          <div className="flex items-center gap-2">
            <Radio size={14} style={{ color: '#10b981' }} />
            <span className="text-xs font-medium" style={{ color: '#10b981' }}>
              {selectedNode.is_seed
                ? 'Seed node — activation round 0'
                : `Activated in round ${selectedNode.activation_round}`}
            </span>
          </div>
          {selectedNode.activated_by !== undefined && selectedNode.activated_by !== null && (
            <p className="text-[11px] font-mono text-emerald-400/80 pl-5">
              Activated by: Node #{selectedNode.activated_by}
            </p>
          )}
          {childrenCount > 0 && (
            <p className="text-[11px] font-mono text-indigo-400/90 pl-5">
              Direct downstream activations: {childrenCount} nodes
            </p>
          )}
          {selectedNode.activation_frequency !== undefined && (
            <p className="text-[11px] text-gray-400 pl-5">
              Activation frequency: {(selectedNode.activation_frequency * 100).toFixed(0)}% of runs
            </p>
          )}
        </div>
      )}

      {/* Stats */}
      <div className="space-y-2.5">
        <div>
          <div className="flex justify-between text-xs mb-1">
            <span style={{ color: '#9ca3af' }}>Activity Level</span>
            <span style={{ color: '#f9fafb' }}>
              {((selectedNode.activity_level || 0) * 100).toFixed(0)}%
            </span>
          </div>
          <ProgressBar value={selectedNode.activity_level || 0} color="#6366f1" />
        </div>

        <div>
          <div className="flex justify-between text-xs mb-1">
            <span style={{ color: '#9ca3af' }}>Influence Score</span>
            <span style={{ color: '#f9fafb' }}>
              {((selectedNode.influence_score || 0) * 100).toFixed(0)}%
            </span>
          </div>
          <ProgressBar value={selectedNode.influence_score || 0} color="#8b5cf6" />
        </div>
      </div>

      {/* Key metrics */}
      <div className="grid grid-cols-2 gap-2">
        <div
          className="rounded-lg p-2.5"
          style={{ background: '#1f2937', border: '1px solid #374151' }}
        >
          <div className="flex items-center gap-1.5 mb-1">
            <Star size={12} style={{ color: '#f59e0b' }} />
            <span className="text-xs" style={{ color: '#9ca3af' }}>PageRank</span>
          </div>
          <span className="text-sm font-mono font-medium" style={{ color: '#f9fafb' }}>
            {(selectedNode.pagerank || 0).toFixed(5)}
          </span>
        </div>

        <div
          className="rounded-lg p-2.5"
          style={{ background: '#1f2937', border: '1px solid #374151' }}
        >
          <div className="flex items-center gap-1.5 mb-1">
            <Users size={12} style={{ color: '#06b6d4' }} />
            <span className="text-xs" style={{ color: '#9ca3af' }}>Community</span>
          </div>
          <span className="text-sm font-mono font-medium" style={{ color: '#f9fafb' }}>
            #{selectedNode.community ?? '—'}
          </span>
        </div>
      </div>

      {/* Interests */}
      {selectedNode.interests && selectedNode.interests.length > 0 && (
        <div>
          <p className="text-xs mb-1.5" style={{ color: '#9ca3af' }}>Interests</p>
          <div className="flex flex-wrap gap-1">
            {selectedNode.interests.map((interest) => (
              <span
                key={interest}
                className="px-2 py-0.5 rounded-full text-xs"
                style={{ background: '#374151', color: '#d1d5db' }}
              >
                {interest}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Node2Vec Similar Users (Phase 5) */}
      {similarNodes.length > 0 && (
        <div
          className="rounded-lg p-2.5"
          style={{ background: '#1f2937', border: '1px solid #374151' }}
        >
          <p className="text-xs font-medium mb-1.5" style={{ color: '#9ca3af' }}>
            Top Similar Users (Node2Vec)
          </p>
          <div className="space-y-1">
            {similarNodes.map((sim) => (
              <div key={sim.node_id} className="flex justify-between items-center text-xs">
                <span className="font-mono text-gray-300">User #{sim.node_id}</span>
                <span className="font-mono text-indigo-400">
                  {(sim.similarity * 100).toFixed(1)}% match
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default NodeInspector;
