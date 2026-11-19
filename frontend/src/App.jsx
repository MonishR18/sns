import { useEffect, useState, lazy, Suspense } from 'react';
import useSimulationStore from './store/simulationStore';
import Sidebar from './components/layout/Sidebar';
import RightPanel from './components/layout/RightPanel';
import { api } from './api/client';

const KnowledgeGraph = lazy(() => import('./components/graph/KnowledgeGraph'));
const SyllabusPanel = lazy(() => import('./components/panels/SyllabusPanel'));
import {
  Share2,
  BookOpen,
  Activity,
  Network,
  Sparkles,
  ArrowRight,
  Flame,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';

function App() {
  const {
    loadInitialData,
    simulationResult,
    isSimulating,
    catalog,
    runSimulation,
  } = useSimulationStore();

  const [activeView, setActiveView] = useState('graph'); // 'graph' | 'syllabus'
  const [backendOnline, setBackendOnline] = useState(null);

  useEffect(() => {
    loadInitialData();

    // Check backend health
    api
      .healthCheck()
      .then(() => setBackendOnline(true))
      .catch(() => setBackendOnline(false));

    const interval = setInterval(() => {
      api
        .healthCheck()
        .then(() => setBackendOnline(true))
        .catch(() => setBackendOnline(false));
    }, 15000);

    return () => clearInterval(interval);
  }, [loadInitialData]);

  return (
    <div
      className="flex flex-col h-screen w-screen overflow-hidden text-gray-100 font-sans"
      style={{ background: '#0a0e17' }}
    >
      {/* Top Application Header */}
      <header
        className="h-14 px-4 flex items-center justify-between border-b shrink-0 z-20"
        style={{ background: '#111827', borderColor: '#374151' }}
      >
        {/* Brand & Target Info */}
        <div className="flex items-center gap-3">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center shadow-lg"
            style={{
              background: 'linear-gradient(135deg, #6366f1 0%, #a855f7 100%)',
              boxShadow: '0 2px 10px rgba(99, 102, 241, 0.4)',
            }}
          >
            <Share2 size={18} className="text-white" />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold tracking-tight text-white">
                ViralScope
              </h1>
              <span
                className="text-[10px] font-semibold px-2 py-0.5 rounded-full"
                style={{
                  background: '#6366f120',
                  color: '#818cf8',
                  border: '1px solid #6366f140',
                }}
              >
                Team CIA
              </span>
              <span
                className="text-[10px] font-medium px-2 py-0.5 rounded-full"
                style={{
                  background: '#10b98120',
                  color: '#34d399',
                  border: '1px solid #10b98140',
                }}
              >
                Target: India 🇮🇳
              </span>
            </div>
            <p className="text-[10px] text-gray-400 font-normal truncate max-w-md hidden md:block">
              Graph-Based Social Media Virality Prediction Through Information Diffusion Analysis
            </p>
          </div>
        </div>

        {/* View Switcher Tabs */}
        <div
          className="flex items-center p-1 rounded-xl border text-xs"
          style={{ background: '#0a0e17', borderColor: '#374151' }}
        >
          <button
            onClick={() => setActiveView('graph')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-medium transition-all"
            style={{
              background: activeView === 'graph' ? '#6366f1' : 'transparent',
              color: activeView === 'graph' ? '#ffffff' : '#9ca3af',
              boxShadow:
                activeView === 'graph' ? '0 2px 8px rgba(99,102,241,0.4)' : 'none',
            }}
          >
            <Activity size={14} />
            <span>Simulation Dashboard</span>
          </button>

          <button
            onClick={() => setActiveView('syllabus')}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg font-medium transition-all"
            style={{
              background: activeView === 'syllabus' ? '#6366f1' : 'transparent',
              color: activeView === 'syllabus' ? '#ffffff' : '#9ca3af',
              boxShadow:
                activeView === 'syllabus'
                  ? '0 2px 8px rgba(99,102,241,0.4)'
                  : 'none',
            }}
          >
            <BookOpen size={14} />
            <span>SNA Syllabus (5 Units)</span>
          </button>
        </div>

        {/* System & Backend Status */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 text-xs">
            {backendOnline === true ? (
              <span className="flex items-center gap-1.5 text-emerald-400 font-mono text-[11px]">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                Backend Live (8000)
              </span>
            ) : backendOnline === false ? (
              <span className="flex items-center gap-1.5 text-amber-400 font-mono text-[11px]">
                <AlertCircle size={13} />
                Connecting Backend...
              </span>
            ) : (
              <span className="flex items-center gap-1.5 text-gray-400 font-mono text-[11px]">
                <span className="w-2 h-2 rounded-full bg-gray-500" />
                Checking API...
              </span>
            )}
          </div>
        </div>
      </header>

      {/* Main Content Area */}
      <div className="flex flex-1 overflow-hidden relative">
        {/* Left Sidebar: Controls & Scenarios */}
        <Sidebar />

        {/* Center Workspace */}
        <main className="flex-1 flex flex-col h-full overflow-hidden relative" style={{ background: '#0a0e17' }}>
          <Suspense fallback={<div className="h-full flex items-center justify-center text-xs text-gray-500 font-mono">Loading component...</div>}>
            {activeView === 'syllabus' ? (
              <div className="h-full overflow-y-auto p-6 max-w-4xl mx-auto w-full">
                <SyllabusPanel />
              </div>
            ) : simulationResult ? (
              <KnowledgeGraph />
            ) : (
              /* Empty State / Welcome Screen */
              <div className="h-full flex flex-col items-center justify-center p-8 text-center overflow-y-auto">
                <div
                  className="w-16 h-16 rounded-2xl flex items-center justify-center mb-5 shadow-2xl relative"
                  style={{
                    background: 'linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%)',
                    boxShadow: '0 8px 32px rgba(99, 102, 241, 0.35)',
                  }}
                >
                  <Network size={32} className="text-white" />
                  <span className="absolute -top-1 -right-1 flex h-3 w-3">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-indigo-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-3 w-3 bg-indigo-500"></span>
                  </span>
                </div>

                <h2 className="text-2xl font-bold text-white mb-2 tracking-tight">
                  Welcome to ViralScope Simulation Lab
                </h2>
                <p className="text-sm text-gray-400 max-w-lg mb-8 leading-relaxed">
                  Empirical social network diffusion simulator evaluating information cascades, 
                  demographic adoption patterns across 6 Indian age cohorts, and multi-metric virality prediction.
                </p>

                {/* Research Question Card */}
                <div
                  className="max-w-xl w-full p-4 rounded-xl border text-left mb-8 shadow-md"
                  style={{
                    background: 'linear-gradient(180deg, #111827 0%, #0d131f 100%)',
                    borderColor: '#374151',
                  }}
                >
                  <div className="flex items-center gap-2 mb-2 text-indigo-400 text-xs font-semibold uppercase tracking-wider">
                    <Sparkles size={14} />
                    <span>Central Research Question</span>
                  </div>
                  <p className="text-xs text-gray-300 italic leading-relaxed">
                    "Can the structural properties of a social network, combined with early information diffusion behaviour, help estimate the potential virality of content?"
                  </p>
                </div>

                {/* 3 Step Workflow */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-3 max-w-2xl w-full text-left mb-8">
                  <div
                    className="p-3.5 rounded-xl border"
                    style={{ background: '#11182780', borderColor: '#374151' }}
                  >
                    <div className="w-6 h-6 rounded-full bg-indigo-500/20 text-indigo-400 flex items-center justify-center font-bold text-xs mb-2">
                      1
                    </div>
                    <h3 className="text-xs font-semibold text-gray-200 mb-1">
                      Select Content & Profile
                    </h3>
                    <p className="text-[11px] text-gray-400">
                      Choose from 28 Indian scenarios across 7 categories and 5 platform network profiles.
                    </p>
                  </div>

                  <div
                    className="p-3.5 rounded-xl border"
                    style={{ background: '#11182780', borderColor: '#374151' }}
                  >
                    <div className="w-6 h-6 rounded-full bg-purple-500/20 text-purple-400 flex items-center justify-center font-bold text-xs mb-2">
                      2
                    </div>
                    <h3 className="text-xs font-semibold text-gray-200 mb-1">
                      Tune Network & Engine
                    </h3>
                    <p className="text-[11px] text-gray-400">
                      Set node population, diffusion algorithm (IC / LT), demographic weights, and seeds.
                    </p>
                  </div>

                  <div
                    className="p-3.5 rounded-xl border"
                    style={{ background: '#11182780', borderColor: '#374151' }}
                  >
                    <div className="w-6 h-6 rounded-full bg-emerald-500/20 text-emerald-400 flex items-center justify-center font-bold text-xs mb-2">
                      3
                    </div>
                    <h3 className="text-xs font-semibold text-gray-200 mb-1">
                      Explore Cascade Analytics
                    </h3>
                    <p className="text-[11px] text-gray-400">
                      Inspect interactive Cytoscape graph, PageRank influencers, Virality Index, and AI insights.
                    </p>
                  </div>
                </div>

                {/* Quick Launch Button */}
                <button
                  onClick={runSimulation}
                  disabled={isSimulating}
                  className="px-6 py-3 rounded-xl font-semibold text-xs tracking-wide text-white transition-all flex items-center gap-2 shadow-xl hover:scale-105 active:scale-95 cursor-pointer"
                  style={{
                    background: 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
                    boxShadow: '0 6px 20px rgba(99, 102, 241, 0.4)',
                  }}
                >
                  <Flame size={16} />
                  <span>Run Demo Simulation</span>
                  <ArrowRight size={14} />
                </button>
              </div>
            )}
          </Suspense>
        </main>

        {/* Right Panel: Virality Score, Analytics, Insights, Node Inspector */}
        <RightPanel />
      </div>

      {/* Persistent Disclaimer Footer (Phase 11) */}
      <footer
        className="h-7 px-4 flex items-center justify-between border-t text-[11px] shrink-0 z-20"
        style={{ background: '#0d131f', borderColor: '#1f2937', color: '#9ca3af' }}
      >
        <span className="truncate">
          <strong className="text-amber-400/90 font-medium">Notice:</strong> Synthetic users are not real individuals. Demographic preferences are simulation assumptions. Profiles are illustrative models, not replicas of platform algorithms. Results are not real-world virality guarantees.
        </span>
        <span className="shrink-0 text-gray-500 font-mono text-[10px] ml-4">
          ViralScope v1.0 • PRD Compliant
        </span>
      </footer>
    </div>
  );
}

export default App;
