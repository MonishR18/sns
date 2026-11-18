import { useEffect, useRef, useState, useCallback } from 'react';
import cytoscape from 'cytoscape';
import coseBilkent from 'cytoscape-cose-bilkent';
import useSimulationStore from '../../store/simulationStore';
import { AGE_GROUP_COLORS } from '../../data/ageGroups';
import GraphModeToggle from './GraphModeToggle';
import { ZoomIn, ZoomOut, Maximize2, Play, Pause, SkipBack } from 'lucide-react';

try {
  cytoscape.use(coseBilkent);
} catch (_) {
  // already registered
}

const COMMUNITY_COLORS = [
  '#6366f1', '#8b5cf6', '#06b6d4', '#10b981',
  '#f59e0b', '#ef4444', '#ec4899', '#14b8a6',
  '#f97316', '#a855f7', '#3b82f6', '#84cc16',
];

export const KnowledgeGraph = () => {
  const containerRef = useRef(null);
  const cyRef = useRef(null);
  const animTimerRef = useRef(null);

  const simulationResult = useSimulationStore((s) => s.simulationResult);
  const graphMode = useSimulationStore((s) => s.graphMode);
  const setGraphMode = useSimulationStore((s) => s.setGraphMode);
  const setSelectedNode = useSimulationStore((s) => s.setSelectedNode);
  const filterAgeGroup = useSimulationStore((s) => s.filterAgeGroup);
  const setFilterAgeGroup = useSimulationStore((s) => s.setFilterAgeGroup);

  const [animPlaying, setAnimPlaying] = useState(false);
  const [animRound, setAnimRound] = useState(0);
  const [totalRounds, setTotalRounds] = useState(0);

  // Build cytoscape elements from simulationResult
  const buildElements = useCallback(() => {
    if (!simulationResult?.network_data) return [];
    const { nodes, edges } = simulationResult.network_data;
    const elements = [];

    nodes.forEach((n) => {
      elements.push({
        data: {
          id: String(n.id),
          label: String(n.id),
          age_group: n.age_group || '25-34',
          pagerank: n.pagerank || 0.001,
          community: n.community ?? 0,
          is_seed: n.is_seed || false,
          activated: n.activated || false,
          activation_round: n.activation_round ?? -1,
          interests: n.interests || [],
          activity_level: n.activity_level || 0.5,
          influence_score: n.influence_score || 0.5,
        },
        group: 'nodes',
      });
    });

    edges.forEach((e, idx) => {
      elements.push({
        data: {
          id: `e${idx}`,
          source: String(e.source),
          target: String(e.target),
          weight: e.weight || 0.1,
          activated: e.activated || false,
        },
        group: 'edges',
      });
    });

    return elements;
  }, [simulationResult]);

  // Compute node style based on current mode
  const getNodeStyle = useCallback(
    (mode, roundFilter = null) => {
      if (mode === 'network') {
        return [
          {
            selector: 'node',
            style: {
              'background-color': (ele) => AGE_GROUP_COLORS[ele.data('age_group')] || '#6366f1',
              'width': (ele) => Math.max(10, Math.min(40, (ele.data('pagerank') || 0.001) * 8000)),
              'height': (ele) => Math.max(10, Math.min(40, (ele.data('pagerank') || 0.001) * 8000)),
              'border-width': (ele) => (ele.data('is_seed') ? 3 : 1),
              'border-color': (ele) => (ele.data('is_seed') ? '#fbbf24' : '#374151'),
              'label': '',
              'opacity': 0.85,
            },
          },
          {
            selector: 'edge',
            style: {
              'line-color': '#374151',
              'width': 0.5,
              'opacity': 0.3,
              'curve-style': 'bezier',
              'target-arrow-shape': 'triangle',
              'target-arrow-color': '#374151',
              'arrow-scale': 0.5,
            },
          },
        ];
      }

      if (mode === 'propagation') {
        return [
          {
            selector: 'node',
            style: {
              'background-color': (ele) => {
                if (ele.data('is_seed')) return '#fbbf24';
                const ar = ele.data('activation_round');
                if (ar === -1) return '#1f2937';
                if (roundFilter !== null && ar > roundFilter) return '#1f2937';
                return '#6366f1';
              },
              'width': (ele) => Math.max(8, Math.min(36, (ele.data('pagerank') || 0.001) * 7000)),
              'height': (ele) => Math.max(8, Math.min(36, (ele.data('pagerank') || 0.001) * 7000)),
              'border-width': (ele) => {
                if (ele.data('is_seed')) return 3;
                const ar = ele.data('activation_round');
                if (roundFilter !== null && ar === roundFilter) return 2;
                return 1;
              },
              'border-color': (ele) => {
                if (ele.data('is_seed')) return '#fbbf24';
                const ar = ele.data('activation_round');
                if (roundFilter !== null && ar === roundFilter) return '#a5b4fc';
                return '#374151';
              },
              'label': '',
              'opacity': (ele) => {
                const ar = ele.data('activation_round');
                if (ele.data('is_seed')) return 1;
                if (ar === -1) return 0.2;
                if (roundFilter !== null && ar > roundFilter) return 0.15;
                return 0.9;
              },
            },
          },
          {
            selector: 'edge[?activated]',
            style: {
              'line-color': '#6366f1',
              'width': 1.5,
              'opacity': 0.5,
              'curve-style': 'bezier',
              'target-arrow-shape': 'triangle',
              'target-arrow-color': '#6366f1',
              'arrow-scale': 0.6,
            },
          },
          {
            selector: 'edge',
            style: {
              'line-color': '#374151',
              'width': 0.3,
              'opacity': 0.1,
              'curve-style': 'bezier',
              'target-arrow-shape': 'none',
            },
          },
        ];
      }

      if (mode === 'communities') {
        return [
          {
            selector: 'node',
            style: {
              'background-color': (ele) =>
                COMMUNITY_COLORS[ele.data('community') % COMMUNITY_COLORS.length] || '#6366f1',
              'width': (ele) => Math.max(10, Math.min(36, (ele.data('pagerank') || 0.001) * 7000)),
              'height': (ele) => Math.max(10, Math.min(36, (ele.data('pagerank') || 0.001) * 7000)),
              'border-width': 1,
              'border-color': '#374151',
              'label': '',
              'opacity': 0.85,
            },
          },
          {
            selector: 'edge',
            style: {
              'line-color': '#374151',
              'width': 0.4,
              'opacity': 0.2,
              'curve-style': 'bezier',
              'target-arrow-shape': 'none',
            },
          },
        ];
      }

      if (mode === 'influential') {
        return [
          {
            selector: 'node',
            style: {
              'background-color': (ele) =>
                ele.data('top_influencer') ? '#fbbf24' : '#1f2937',
              'width': (ele) =>
                ele.data('top_influencer')
                  ? Math.max(20, Math.min(50, (ele.data('pagerank') || 0.001) * 12000))
                  : Math.max(6, Math.min(18, (ele.data('pagerank') || 0.001) * 5000)),
              'height': (ele) =>
                ele.data('top_influencer')
                  ? Math.max(20, Math.min(50, (ele.data('pagerank') || 0.001) * 12000))
                  : Math.max(6, Math.min(18, (ele.data('pagerank') || 0.001) * 5000)),
              'border-width': (ele) => (ele.data('top_influencer') ? 3 : 1),
              'border-color': (ele) => (ele.data('top_influencer') ? '#f97316' : '#374151'),
              'label': (ele) => (ele.data('top_influencer') ? ele.data('id') : ''),
              'color': '#f9fafb',
              'font-size': 9,
              'text-valign': 'bottom',
              'text-margin-y': 4,
              'opacity': (ele) => (ele.data('top_influencer') ? 1 : 0.3),
            },
          },
          {
            selector: 'edge[?influencer_edge]',
            style: {
              'line-color': '#fbbf24',
              'width': 1.5,
              'opacity': 0.5,
              'curve-style': 'bezier',
              'target-arrow-shape': 'triangle',
              'target-arrow-color': '#fbbf24',
              'arrow-scale': 0.6,
            },
          },
          {
            selector: 'edge',
            style: {
              'line-color': '#374151',
              'width': 0.3,
              'opacity': 0.08,
              'curve-style': 'bezier',
              'target-arrow-shape': 'none',
            },
          },
        ];
      }

      return [];
    },
    []
  );

  // Initialize / re-initialize cytoscape
  useEffect(() => {
    if (!containerRef.current || !simulationResult?.network_data) return;

    // Destroy old instance
    if (cyRef.current) {
      cyRef.current.destroy();
      cyRef.current = null;
    }

    const elements = buildElements();

    // Mark top 10 influencers
    if (simulationResult.top_influencers) {
      const topIds = new Set(simulationResult.top_influencers.map((n) => String(n.id || n)));
      elements.forEach((el) => {
        if (el.group === 'nodes' && topIds.has(el.data.id)) {
          el.data.top_influencer = true;
        }
      });
      elements.forEach((el) => {
        if (el.group === 'edges') {
          if (topIds.has(el.data.source) || topIds.has(el.data.target)) {
            el.data.influencer_edge = true;
          }
        }
      });
    }

    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: getNodeStyle(graphMode),
      layout: {
        name: elements.length > 800 ? 'cose' : 'cose-bilkent',
        animate: false,
        randomize: true,
        nodeRepulsion: 4500,
        idealEdgeLength: 50,
        edgeElasticity: 0.1,
        gravity: 0.25,
        numIter: 1000,
        tile: true,
        tilingPaddingVertical: 10,
        tilingPaddingHorizontal: 10,
      },
      wheelSensitivity: 0.3,
      minZoom: 0.05,
      maxZoom: 5,
    });

    cy.on('tap', 'node', (evt) => {
      setSelectedNode(evt.target.data());
    });

    cy.on('tap', (evt) => {
      if (evt.target === cy) setSelectedNode(null);
    });

    cyRef.current = cy;

    // Propagation rounds setup
    if (simulationResult.propagation_history) {
      setTotalRounds(simulationResult.propagation_history.length);
    }
    setAnimRound(0);
    setAnimPlaying(false);

    return () => {
      if (animTimerRef.current) clearInterval(animTimerRef.current);
      cy.destroy();
      cyRef.current = null;
    };
  }, [simulationResult]);

  // Update styles when mode changes
  useEffect(() => {
    if (!cyRef.current) return;
    if (animTimerRef.current) {
      clearInterval(animTimerRef.current);
      animTimerRef.current = null;
    }
    setAnimPlaying(false);
    setAnimRound(0);
    cyRef.current.style(getNodeStyle(graphMode));
  }, [graphMode]);

  // Age group filter
  useEffect(() => {
    if (!cyRef.current) return;
    if (!filterAgeGroup) {
      cyRef.current.nodes().style('opacity', null);
      cyRef.current.edges().style('opacity', null);
    } else {
      cyRef.current.nodes().forEach((n) => {
        n.style('opacity', n.data('age_group') === filterAgeGroup ? 0.95 : 0.08);
      });
      cyRef.current.edges().style('opacity', 0.05);
    }
  }, [filterAgeGroup]);

  // Propagation animation step
  const stepToRound = useCallback(
    (round) => {
      if (!cyRef.current) return;
      cyRef.current.style(getNodeStyle('propagation', round));
    },
    [getNodeStyle]
  );

  useEffect(() => {
    if (graphMode !== 'propagation') return;
    stepToRound(animRound);
  }, [animRound, graphMode, stepToRound]);

  // Animation play/pause
  useEffect(() => {
    if (!animPlaying || graphMode !== 'propagation') return;
    animTimerRef.current = setInterval(() => {
      setAnimRound((r) => {
        const next = r + 1;
        if (next >= totalRounds) {
          setAnimPlaying(false);
          return totalRounds - 1;
        }
        return next;
      });
    }, 1000);

    return () => {
      if (animTimerRef.current) clearInterval(animTimerRef.current);
    };
  }, [animPlaying, graphMode, totalRounds]);

  const handleZoomIn = () => cyRef.current?.zoom({ level: cyRef.current.zoom() * 1.3 });
  const handleZoomOut = () => cyRef.current?.zoom({ level: cyRef.current.zoom() * 0.75 });
  const handleFit = () => cyRef.current?.fit(undefined, 40);

  return (
    <div className="relative w-full h-full" style={{ background: '#0a0e17' }}>
      {/* Cytoscape container */}
      <div ref={containerRef} className="w-full h-full" />

      {/* Controls overlay — top */}
      <div className="absolute top-4 left-1/2 -translate-x-1/2 flex flex-col items-center gap-2 z-10">
        <GraphModeToggle mode={graphMode} onChange={setGraphMode} />

        {graphMode === 'propagation' && totalRounds > 0 && (
          <div
            className="flex items-center gap-2 px-3 py-2 rounded-lg text-xs"
            style={{ background: '#111827cc', border: '1px solid #374151' }}
          >
            <button
              onClick={() => { setAnimRound(0); setAnimPlaying(false); }}
              className="text-gray-400 hover:text-white transition-colors"
            >
              <SkipBack size={14} />
            </button>
            <button
              onClick={() => setAnimPlaying((p) => !p)}
              className="text-indigo-400 hover:text-indigo-200 transition-colors"
            >
              {animPlaying ? <Pause size={16} /> : <Play size={16} />}
            </button>
            <span style={{ color: '#9ca3af' }}>
              Round {animRound} / {totalRounds - 1}
            </span>
            <input
              type="range"
              min={0}
              max={totalRounds - 1}
              value={animRound}
              onChange={(e) => { setAnimRound(Number(e.target.value)); setAnimPlaying(false); }}
              className="w-24"
              style={{ accentColor: '#6366f1' }}
            />
          </div>
        )}
      </div>

      {/* Age group filter — top right */}
      <div className="absolute top-4 right-4 z-10">
        <select
          value={filterAgeGroup || ''}
          onChange={(e) => setFilterAgeGroup(e.target.value || null)}
          className="text-xs rounded-lg px-2 py-1.5"
          style={{
            background: '#111827',
            border: '1px solid #374151',
            color: '#9ca3af',
            outline: 'none',
          }}
        >
          <option value="">All age groups</option>
          <option value="18-24">18–24</option>
          <option value="25-34">25–34</option>
          <option value="35-44">35–44</option>
          <option value="45-54">45–54</option>
          <option value="55-64">55–64</option>
          <option value="65+">65+</option>
        </select>
      </div>

      {/* Zoom controls — bottom right */}
      <div
        className="absolute bottom-6 right-4 flex flex-col gap-1 z-10"
      >
        {[
          { icon: <ZoomIn size={16} />, action: handleZoomIn, tip: 'Zoom in' },
          { icon: <ZoomOut size={16} />, action: handleZoomOut, tip: 'Zoom out' },
          { icon: <Maximize2 size={14} />, action: handleFit, tip: 'Fit' },
        ].map(({ icon, action, tip }) => (
          <button
            key={tip}
            onClick={action}
            title={tip}
            className="flex items-center justify-center w-8 h-8 rounded-lg transition-colors hover:text-white text-gray-400"
            style={{ background: '#1f2937', border: '1px solid #374151' }}
          >
            {icon}
          </button>
        ))}
      </div>

      {/* Age group legend — bottom left */}
      {graphMode === 'network' && (
        <div
          className="absolute bottom-6 left-4 z-10 p-2 rounded-lg"
          style={{ background: '#111827cc', border: '1px solid #374151' }}
        >
          <p className="text-xs mb-1" style={{ color: '#9ca3af' }}>Age Groups</p>
          {Object.entries({
            '18-24': '#6366f1',
            '25-34': '#8b5cf6',
            '35-44': '#06b6d4',
            '45-54': '#10b981',
            '55-64': '#f59e0b',
            '65+': '#ef4444',
          }).map(([group, color]) => (
            <div key={group} className="flex items-center gap-1.5 mb-0.5">
              <div className="w-2.5 h-2.5 rounded-full" style={{ background: color }} />
              <span className="text-xs" style={{ color: '#9ca3af' }}>{group}</span>
            </div>
          ))}
        </div>
      )}

      {graphMode === 'communities' && simulationResult?.network_stats?.n_communities && (
        <div
          className="absolute bottom-6 left-4 z-10 p-2 rounded-lg text-xs"
          style={{ background: '#111827cc', border: '1px solid #374151', color: '#9ca3af' }}
        >
          {simulationResult.network_stats.n_communities} communities detected
        </div>
      )}
    </div>
  );
};

export default KnowledgeGraph;
