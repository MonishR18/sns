import { useEffect, useRef, useState, useCallback } from 'react';
import cytoscape from 'cytoscape';
import coseBilkent from 'cytoscape-cose-bilkent';
import useSimulationStore from '../../store/simulationStore';
import { AGE_GROUP_COLORS } from '../../data/ageGroups';
import GraphModeToggle from './GraphModeToggle';
import { ZoomIn, ZoomOut, Maximize2, Play, Pause, SkipBack, Layers, Eye, EyeOff } from 'lucide-react';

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
  const [showLayerPanel, setShowLayerPanel] = useState(false);
  const [highlightedPathInfo, setHighlightedPathInfo] = useState(null);

  // Layer visibility toggles (Phase 6 requirement)
  const [nodeLayers, setNodeLayers] = useState({
    user: true,
    content: true,
    topic: true,
    community: false,
  });

  const [edgeLayers, setEdgeLayers] = useState({
    connected_to: true,
    shares: true,
    influences: true,
    belongs_to: false,
    related_to: true,
  });

  // Build cytoscape elements from simulationResult (supports full knowledge_graph or fallback)
  const buildElements = useCallback(() => {
    if (!simulationResult) return [];

    const kg = simulationResult.knowledge_graph;
    if (kg && kg.nodes && kg.nodes.length > 0) {
      const elements = [];
      kg.nodes.forEach((n) => {
        elements.push({
          data: {
            id: String(n.id),
            label: n.type === 'user' ? '' : (n.label || String(n.id)),
            type: n.type || 'user',
            age_group: (!n.type || n.type === 'user') ? (n.age_group || '25-34') : '',
            pagerank: n.pagerank || 0.001,
            community: n.community ?? 0,
            is_seed: n.is_seed || false,
            activated: n.activated || false,
            activation_round: n.activation_round ?? -1,
            activated_by: n.activated_by ?? null,
            activation_frequency: n.activation_frequency || 0.0,
            interests: n.interests || [],
            activity_level: n.activity_level || 0.5,
            influence_score: n.influence_score || 0.5,
            top_influencer: n.top_influencer || false,
            tag: n.tag || '',
            category: n.category || '',
            appeal_factor: n.appeal_factor || 0.5,
            size: n.size || 0,
            reach_rate: n.reach_rate || 0.0,
          },
          group: 'nodes',
        });
      });

      kg.edges.forEach((e, idx) => {
        elements.push({
          data: {
            id: e.id || `e_${idx}`,
            source: String(e.source),
            target: String(e.target),
            type: e.type || 'connected_to',
            weight: e.weight || 0.5,
            round: e.round ?? null,
            activated: e.type === 'shares' || e.type === 'influences',
            influencer_edge: e.type === 'influences',
          },
          group: 'edges',
        });
      });
      return elements;
    }

    // Fallback: network_data
    if (!simulationResult.network_data) return [];
    const { nodes, edges } = simulationResult.network_data;
    const elements = [];

    nodes.forEach((n) => {
      elements.push({
        data: {
          id: String(n.id),
          label: '',
          type: 'user',
          age_group: n.age_group || '25-34',
          pagerank: n.pagerank || 0.001,
          community: n.community ?? 0,
          is_seed: n.is_seed || false,
          activated: n.activated || false,
          activation_round: n.activation_round ?? -1,
          activated_by: n.activated_by ?? null,
          interests: n.interests || [],
          activity_level: n.activity_level || 0.5,
          influence_score: n.influence_score || 0.5,
          top_influencer: n.top_influencer || false,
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
          type: 'connected_to',
          weight: e.weight || 0.5,
          activated: false,
        },
        group: 'edges',
      });
    });

    return elements;
  }, [simulationResult]);

  // Stylesheet
  const getGraphStyle = useCallback((mode, roundFilter = null) => {
    return [
      // Base node styling by type
      {
        selector: 'node[type = "user"]',
        style: {
          'background-color': (ele) => {
            if (mode === 'communities') {
              return COMMUNITY_COLORS[ele.data('community') % COMMUNITY_COLORS.length] || '#6366f1';
            }
            if (mode === 'propagation') {
              if (ele.data('is_seed')) return '#fbbf24';
              const ar = ele.data('activation_round');
              if (ar === -1) return '#1f2937';
              if (roundFilter !== null && ar > roundFilter) return '#1f2937';
              return '#6366f1';
            }
            if (mode === 'influential') {
              return ele.data('top_influencer') ? '#fbbf24' : '#1f2937';
            }
            return AGE_GROUP_COLORS[ele.data('age_group')] || '#6366f1';
          },
          'width': (ele) => {
            if (mode === 'influential') {
              return ele.data('top_influencer') ? 26 : 8;
            }
            return Math.max(8, Math.min(32, (ele.data('pagerank') || 0.001) * 7000));
          },
          'height': (ele) => {
            if (mode === 'influential') {
              return ele.data('top_influencer') ? 26 : 8;
            }
            return Math.max(8, Math.min(32, (ele.data('pagerank') || 0.001) * 7000));
          },
          'border-width': (ele) => (ele.data('is_seed') ? 3 : 1),
          'border-color': (ele) => (ele.data('is_seed') ? '#fbbf24' : '#374151'),
          'opacity': (ele) => {
            if (mode === 'propagation') {
              const ar = ele.data('activation_round');
              if (ele.data('is_seed')) return 1;
              if (ar === -1) return 0.2;
              if (roundFilter !== null && ar > roundFilter) return 0.15;
              return 0.9;
            }
            if (mode === 'influential') {
              return ele.data('top_influencer') ? 1.0 : 0.25;
            }
            return 0.85;
          },
        },
      },
      // Content node
      {
        selector: 'node[type = "content"]',
        style: {
          'shape': 'diamond',
          'background-color': '#ec4899',
          'width': 36,
          'height': 36,
          'border-width': 2,
          'border-color': '#f472b6',
          'label': 'data(label)',
          'color': '#f9fafb',
          'font-size': 10,
          'text-valign': 'bottom',
          'text-margin-y': 4,
          'z-index': 100,
        },
      },
      // Topic nodes
      {
        selector: 'node[type = "topic"]',
        style: {
          'shape': 'round-rectangle',
          'background-color': '#059669',
          'width': 50,
          'height': 20,
          'border-width': 1,
          'border-color': '#34d399',
          'label': 'data(label)',
          'color': '#ecfdf5',
          'font-size': 9,
          'text-valign': 'center',
          'text-halign': 'center',
          'z-index': 50,
        },
      },
      // Community aggregate nodes
      {
        selector: 'node[type = "community"]',
        style: {
          'shape': 'hexagon',
          'background-color': '#d97706',
          'width': 44,
          'height': 44,
          'border-width': 2,
          'border-color': '#f59e0b',
          'label': 'data(label)',
          'color': '#fffbeb',
          'font-size': 9,
          'text-valign': 'bottom',
          'text-margin-y': 4,
          'z-index': 40,
        },
      },
      // Base edges: connected_to (with arrowheads for directed graph per Phase 3)
      {
        selector: 'edge[type = "connected_to"]',
        style: {
          'line-color': '#374151',
          'width': 0.6,
          'opacity': 0.25,
          'curve-style': 'bezier',
          'target-arrow-shape': 'triangle',
          'target-arrow-color': '#374151',
          'arrow-scale': 0.5,
        },
      },
      // Activation edges: shares
      {
        selector: 'edge[type = "shares"]',
        style: {
          'line-color': '#6366f1',
          'width': 1.8,
          'opacity': 0.75,
          'curve-style': 'bezier',
          'target-arrow-shape': 'triangle',
          'target-arrow-color': '#6366f1',
          'arrow-scale': 0.7,
          'z-index': 80,
        },
      },
      // Influencer activation edges: influences
      {
        selector: 'edge[type = "influences"]',
        style: {
          'line-color': '#fbbf24',
          'width': 2.4,
          'opacity': 0.9,
          'curve-style': 'bezier',
          'target-arrow-shape': 'triangle',
          'target-arrow-color': '#fbbf24',
          'arrow-scale': 0.8,
          'z-index': 90,
        },
      },
      // Belongs_to edges (user -> community)
      {
        selector: 'edge[type = "belongs_to"]',
        style: {
          'line-color': '#d97706',
          'line-style': 'dashed',
          'width': 0.8,
          'opacity': 0.35,
          'curve-style': 'bezier',
          'target-arrow-shape': 'none',
        },
      },
      // Related_to edges (content -> topic)
      {
        selector: 'edge[type = "related_to"]',
        style: {
          'line-color': '#10b981',
          'width': 1.2,
          'opacity': 0.6,
          'curve-style': 'bezier',
          'target-arrow-shape': 'triangle',
          'target-arrow-color': '#10b981',
          'arrow-scale': 0.6,
          'z-index': 60,
        },
      },
      // Propagation path highlighting classes (Phase 6 requirement)
      {
        selector: '.path-highlight',
        style: {
          'background-color': '#f43f5e',
          'border-width': 3,
          'border-color': '#ffffff',
          'opacity': 1.0,
          'z-index': 999,
        },
      },
      {
        selector: '.path-seed',
        style: {
          'background-color': '#fbbf24',
          'border-width': 4,
          'border-color': '#ffffff',
          'opacity': 1.0,
          'z-index': 1000,
        },
      },
      {
        selector: '.path-edge',
        style: {
          'line-color': '#f43f5e',
          'target-arrow-color': '#f43f5e',
          'width': 3.0,
          'opacity': 1.0,
          'z-index': 998,
        },
      },
      {
        selector: '.path-dimmed',
        style: {
          'opacity': 0.08,
        },
      },
    ];
  }, []);

  // Initialize cytoscape
  useEffect(() => {
    if (!containerRef.current || !simulationResult) return;

    if (cyRef.current) {
      cyRef.current.destroy();
      cyRef.current = null;
    }

    const elements = buildElements();
    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: getGraphStyle(graphMode),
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

    // Tap node handler: sets inspector and highlights propagation path (Phase 6)
    cy.on('tap', 'node', (evt) => {
      const node = evt.target;
      setSelectedNode(node.data());

      // Propagation path highlighting
      cy.elements().removeClass('path-highlight path-seed path-edge path-dimmed');

      const isActivated = node.data('activated') || node.data('activation_round') >= 0;
      if (isActivated && node.data('type') === 'user') {
        const pathNodeIds = new Set([node.id()]);
        const pathEdgeIds = new Set();
        let rootSeedId = node.data('is_seed') ? node.id() : null;

        // Trace up to seed ancestor
        let curId = node.id();
        let parentId = node.data('activated_by');
        let depth = 0;

        while (parentId !== null && parentId !== undefined && depth < 30) {
          depth++;
          pathNodeIds.add(String(parentId));
          const parentNode = cy.getElementById(String(parentId));
          if (parentNode.length) {
            const edge = cy.edges(`[source = "${parentId}"][target = "${curId}"]`);
            if (edge.length) pathEdgeIds.add(edge.id());
            if (parentNode.data('is_seed')) {
              rootSeedId = String(parentId);
              break;
            }
            curId = String(parentId);
            parentId = parentNode.data('activated_by');
          } else {
            break;
          }
        }

        // Trace downstream children
        const queue = [node.id()];
        let downstreamCount = 0;
        while (queue.length > 0 && downstreamCount < 200) {
          const u = queue.shift();
          const children = cy.nodes().filter((n) => String(n.data('activated_by')) === u);
          children.forEach((ch) => {
            if (!pathNodeIds.has(ch.id())) {
              pathNodeIds.add(ch.id());
              const edge = cy.edges(`[source = "${u}"][target = "${ch.id()}"]`);
              if (edge.length) pathEdgeIds.add(edge.id());
              queue.push(ch.id());
              downstreamCount++;
            }
          });
        }

        // Dim everything else, highlight path
        cy.elements().addClass('path-dimmed');
        pathNodeIds.forEach((id) => {
          const el = cy.getElementById(id);
          el.removeClass('path-dimmed');
          if (el.data('is_seed')) {
            el.addClass('path-seed');
          } else {
            el.addClass('path-highlight');
          }
        });
        pathEdgeIds.forEach((id) => {
          cy.getElementById(id).removeClass('path-dimmed').addClass('path-edge');
        });

        setHighlightedPathInfo({
          targetId: node.id(),
          rootSeedId: rootSeedId ?? 'unknown',
          pathLength: depth,
          downstreamCount,
        });
      } else {
        setHighlightedPathInfo(null);
      }
    });

    // Tap background: clears selection and path highlight
    cy.on('tap', (evt) => {
      if (evt.target === cy) {
        setSelectedNode(null);
        setHighlightedPathInfo(null);
        cy.elements().removeClass('path-highlight path-seed path-edge path-dimmed');
      }
    });

    cyRef.current = cy;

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
  }, [simulationResult, buildElements, getGraphStyle]);

  // Update styles on mode change
  useEffect(() => {
    if (!cyRef.current) return;
    if (animTimerRef.current) {
      clearInterval(animTimerRef.current);
      animTimerRef.current = null;
    }
    setAnimPlaying(false);
    setAnimRound(0);
    cyRef.current.style(getGraphStyle(graphMode));
  }, [graphMode, getGraphStyle]);

  // Apply layer visibility toggles
  useEffect(() => {
    if (!cyRef.current) return;
    const cy = cyRef.current;
    // Node layers
    Object.entries(nodeLayers).forEach(([type, enabled]) => {
      cy.nodes(`[type = "${type}"]`).style('display', enabled ? 'element' : 'none');
    });
    // Edge layers
    Object.entries(edgeLayers).forEach(([type, enabled]) => {
      cy.edges(`[type = "${type}"]`).style('display', enabled ? 'element' : 'none');
    });
  }, [nodeLayers, edgeLayers, simulationResult]);

  // Age group filter
  useEffect(() => {
    if (!cyRef.current) return;
    if (!filterAgeGroup) {
      cyRef.current.nodes('[type = "user"]').style('opacity', null);
    } else {
      cyRef.current.nodes('[type = "user"]').forEach((n) => {
        n.style('opacity', n.data('age_group') === filterAgeGroup ? 0.95 : 0.08);
      });
    }
  }, [filterAgeGroup, simulationResult]);

  // Animation step
  const stepToRound = useCallback(
    (round) => {
      if (!cyRef.current) return;
      cyRef.current.style(getGraphStyle('propagation', round));
    },
    [getGraphStyle]
  );

  useEffect(() => {
    if (graphMode !== 'propagation') return;
    stepToRound(animRound);
  }, [animRound, graphMode, stepToRound]);

  // Play/pause loop
  useEffect(() => {
    if (!animPlaying) {
      if (animTimerRef.current) clearInterval(animTimerRef.current);
      return;
    }
    animTimerRef.current = setInterval(() => {
      setAnimRound((prev) => {
        if (prev >= totalRounds - 1) {
          setAnimPlaying(false);
          return prev;
        }
        return prev + 1;
      });
    }, 800);
    return () => {
      if (animTimerRef.current) clearInterval(animTimerRef.current);
    };
  }, [animPlaying, totalRounds]);

  const handleZoomIn = () => cyRef.current?.zoom(cyRef.current.zoom() * 1.3);
  const handleZoomOut = () => cyRef.current?.zoom(cyRef.current.zoom() * 0.75);
  const handleFit = () => cyRef.current?.fit(50);
  const handleResetAnim = () => {
    setAnimPlaying(false);
    setAnimRound(0);
  };

  return (
    <div className="relative w-full h-full" style={{ background: '#0a0e17' }}>
      {/* Cytoscape canvas container */}
      <div ref={containerRef} className="w-full h-full" />

      {/* Top Bar: Mode toggles + Layer toggles button */}
      <div className="absolute top-4 left-4 z-10 flex items-center gap-2">
        <GraphModeToggle mode={graphMode} onChange={setGraphMode} />
        <button
          onClick={() => setShowLayerPanel((v) => !v)}
          className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border text-xs font-medium transition-all"
          style={{
            background: showLayerPanel ? '#6366f120' : '#111827cc',
            borderColor: showLayerPanel ? '#6366f1' : '#374151',
            color: showLayerPanel ? '#a5b4fc' : '#9ca3af',
          }}
          title="Toggle Layers"
        >
          <Layers size={13} />
          <span>Layers</span>
        </button>
      </div>

      {/* Layer Toggles Panel (Phase 6 requirement) */}
      {showLayerPanel && (
        <div
          className="absolute top-14 left-4 z-20 p-3 rounded-xl border text-xs shadow-2xl backdrop-blur-md w-64"
          style={{ background: '#111827f0', borderColor: '#374151' }}
        >
          <div className="flex justify-between items-center mb-2 pb-1.5 border-b border-gray-800">
            <span className="font-semibold text-gray-200">Layer Toggles</span>
            <span className="text-[10px] text-gray-400">PRD Section 10</span>
          </div>

          <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
            Node Types
          </p>
          <div className="space-y-1 mb-3">
            {[
              { id: 'user', label: 'Users', color: '#6366f1' },
              { id: 'content', label: 'Content (1 node)', color: '#ec4899' },
              { id: 'topic', label: 'Topics (Tags)', color: '#059669' },
              { id: 'community', label: 'Communities', color: '#d97706' },
            ].map(({ id, label, color }) => (
              <label key={id} className="flex items-center justify-between text-gray-300 cursor-pointer py-0.5">
                <span className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full" style={{ background: color }} />
                  {label}
                </span>
                <input
                  type="checkbox"
                  checked={nodeLayers[id]}
                  onChange={(e) => setNodeLayers({ ...nodeLayers, [id]: e.target.checked })}
                  className="rounded bg-gray-800 border-gray-700 text-indigo-500 focus:ring-0"
                />
              </label>
            ))}
          </div>

          <p className="text-[10px] font-semibold text-gray-400 uppercase tracking-wider mb-1">
            Edge Types
          </p>
          <div className="space-y-1">
            {[
              { id: 'connected_to', label: 'connected_to (Social)', color: '#4b5563' },
              { id: 'shares', label: 'shares (Diffusion)', color: '#6366f1' },
              { id: 'influences', label: 'influences (Influencer)', color: '#fbbf24' },
              { id: 'belongs_to', label: 'belongs_to (Community)', color: '#d97706' },
              { id: 'related_to', label: 'related_to (Topic)', color: '#10b981' },
            ].map(({ id, label, color }) => (
              <label key={id} className="flex items-center justify-between text-gray-300 cursor-pointer py-0.5">
                <span className="flex items-center gap-1.5">
                  <span className="w-2 h-0.5" style={{ background: color }} />
                  {label}
                </span>
                <input
                  type="checkbox"
                  checked={edgeLayers[id]}
                  onChange={(e) => setEdgeLayers({ ...edgeLayers, [id]: e.target.checked })}
                  className="rounded bg-gray-800 border-gray-700 text-indigo-500 focus:ring-0"
                />
              </label>
            ))}
          </div>
        </div>
      )}

      {/* Path Highlight Banner (Phase 6 requirement) */}
      {highlightedPathInfo && (
        <div
          className="absolute top-4 right-4 z-10 px-3 py-1.5 rounded-lg border text-xs flex items-center gap-2 backdrop-blur-md"
          style={{ background: '#881337cc', borderColor: '#f43f5e', color: '#ffe4e6' }}
        >
          <span className="w-2 h-2 rounded-full bg-rose-500 animate-pulse" />
          <span>
            Path to Node #{highlightedPathInfo.targetId}: seed #{highlightedPathInfo.rootSeedId} (depth {highlightedPathInfo.pathLength})
            {highlightedPathInfo.downstreamCount > 0 && ` • ${highlightedPathInfo.downstreamCount} downstream`}
          </span>
          <button
            onClick={() => {
              setHighlightedPathInfo(null);
              cyRef.current?.elements().removeClass('path-highlight path-seed path-edge path-dimmed');
            }}
            className="ml-2 text-rose-300 hover:text-white font-bold"
          >
            ✕
          </button>
        </div>
      )}

      {/* Propagation scrubber (only in propagation mode) */}
      {graphMode === 'propagation' && totalRounds > 0 && (
        <div
          className="absolute bottom-6 left-1/2 -translate-x-1/2 z-10 flex items-center gap-3 px-4 py-2.5 rounded-xl border backdrop-blur-md"
          style={{ background: '#111827dd', borderColor: '#374151' }}
        >
          <button
            onClick={handleResetAnim}
            title="Reset"
            className="text-gray-400 hover:text-white transition-colors"
          >
            <SkipBack size={15} />
          </button>
          <button
            onClick={() => setAnimPlaying((p) => !p)}
            title={animPlaying ? 'Pause' : 'Play'}
            className="p-1 rounded-lg transition-colors"
            style={{ background: '#6366f1', color: '#fff' }}
          >
            {animPlaying ? <Pause size={15} /> : <Play size={15} />}
          </button>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono font-medium text-gray-200">
              Round {animRound} / {totalRounds - 1}
            </span>
            <input
              type="range"
              min={0}
              max={totalRounds - 1}
              value={animRound}
              onChange={(e) => {
                setAnimPlaying(false);
                setAnimRound(Number(e.target.value));
              }}
              className="w-32 h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
            />
          </div>
        </div>
      )}

      {/* Age group selector (in network mode) */}
      {graphMode === 'network' && (
        <div className="absolute top-4 right-4 z-10">
          <select
            value={filterAgeGroup || ''}
            onChange={(e) => setFilterAgeGroup(e.target.value || null)}
            className="text-xs rounded-lg px-2.5 py-1.5 border font-medium focus:outline-none focus:border-indigo-500 cursor-pointer"
            style={{ background: '#111827cc', borderColor: '#374151', color: '#d1d5db' }}
          >
            <option value="">All Age Cohorts</option>
            <option value="18-24">18–24 Cohort</option>
            <option value="25-34">25–34 Cohort</option>
            <option value="35-44">35–44 Cohort</option>
            <option value="45-54">45–54 Cohort</option>
            <option value="55-64">55–64 Cohort</option>
            <option value="65+">65+ Cohort</option>
          </select>
        </div>
      )}

      {/* Zoom controls */}
      <div className="absolute bottom-6 right-4 flex flex-col gap-1 z-10">
        {[
          { icon: <ZoomIn size={16} />, action: handleZoomIn, tip: 'Zoom in' },
          { icon: <ZoomOut size={16} />, action: handleZoomOut, tip: 'Zoom out' },
          { icon: <Maximize2 size={14} />, action: handleFit, tip: 'Fit canvas' },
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

      {/* Age group legend (network mode) */}
      {graphMode === 'network' && (
        <div
          className="absolute bottom-6 left-4 z-10 p-2.5 rounded-xl border backdrop-blur-md"
          style={{ background: '#111827cc', borderColor: '#374151' }}
        >
          <p className="text-[11px] font-semibold mb-1 text-gray-400">Age Cohorts</p>
          {Object.entries(AGE_GROUP_COLORS).map(([group, color]) => (
            <div key={group} className="flex items-center gap-1.5 mb-0.5">
              <div className="w-2.5 h-2.5 rounded-full" style={{ background: color }} />
              <span className="text-[11px] text-gray-300 font-mono">{group}</span>
            </div>
          ))}
        </div>
      )}

      {/* Communities count badge */}
      {graphMode === 'communities' && simulationResult?.network_metrics?.n_communities && (
        <div
          className="absolute bottom-6 left-4 z-10 p-2.5 rounded-xl border text-xs backdrop-blur-md"
          style={{ background: '#111827cc', borderColor: '#374151', color: '#9ca3af' }}
        >
          {simulationResult.network_metrics.n_communities} communities detected (Louvain)
        </div>
      )}
    </div>
  );
};

export default KnowledgeGraph;
