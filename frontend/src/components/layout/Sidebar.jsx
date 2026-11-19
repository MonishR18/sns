import { useEffect } from 'react';
import useSimulationStore from '../../store/simulationStore';
import Spinner from '../ui/Spinner';
import Badge from '../ui/Badge';
import {
  Sparkles,
  Sliders,
  Users,
  Layers,
  Share2,
  Cpu,
  RefreshCw,
  Flame,
  Info
} from 'lucide-react';

const PROFILE_ICONS = {
  platform_neutral: Layers,
  follower_centric: Users,
  recommendation_centric: Sparkles,
  repost_centric: Share2,
  community_centric: Cpu,
};

export const Sidebar = () => {
  const {
    catalog,
    profiles,
    selectedCategory,
    selectedContent,
    selectedProfile,
    demographicMode,
    nNodes,
    nSeeds,
    nRuns,
    diffusionModel,
    seed,
    seedStrategy,
    graphModelOverride,
    isSimulating,
    error,
    setSelectedCategory,
    setSelectedContent,
    setSelectedProfile,
    setDemographicMode,
    setNNodes,
    setNSeeds,
    setNRuns,
    setDiffusionModel,
    setSeed,
    setSeedStrategy,
    setGraphModelOverride,
    isGenerating,
    networkId,
    generateNetwork,
    runSimulation,
  } = useSimulationStore();

  // Auto-select first category, content, and profile on load if not selected
  useEffect(() => {
    if (catalog?.categories?.length && !selectedCategory) {
      const firstCat = catalog.categories[0];
      setSelectedCategory(firstCat);
      if (firstCat.scenarios?.length) {
        setSelectedContent(firstCat.scenarios[0]);
      }
    }
  }, [catalog, selectedCategory, setSelectedCategory, setSelectedContent]);

  useEffect(() => {
    if (profiles?.profiles?.length && !selectedProfile) {
      setSelectedProfile(profiles.profiles[0]);
    }
  }, [profiles, selectedProfile, setSelectedProfile]);

  const categories = catalog?.categories || [];
  const activeScenarios = selectedCategory?.scenarios || [];
  const profileList = profiles?.profiles || [];

  return (
    <aside
      className="flex flex-col h-full overflow-hidden"
      style={{
        width: 340,
        minWidth: 320,
        background: '#111827',
        borderRight: '1px solid #374151',
      }}
    >
      {/* Sidebar Header */}
      <div
        className="p-3 border-b flex items-center justify-between shrink-0"
        style={{ borderColor: '#374151', background: '#0d131f' }}
      >
        <div className="flex items-center gap-2">
          <Sliders size={16} className="text-indigo-400" />
          <span className="text-xs font-semibold tracking-wider uppercase text-gray-200">
            Simulation Setup
          </span>
        </div>
        <span className="text-[11px] text-gray-400 font-mono">v1.0</span>
      </div>

      {/* Scrollable controls */}
      <div className="flex-1 overflow-y-auto p-3 space-y-4 text-xs">
        {/* Step 1: Content Category */}
        <div>
          <label className="block text-[11px] font-semibold text-gray-300 uppercase tracking-wider mb-1.5 flex items-center justify-between">
            <span>1. Content Category</span>
            <span className="text-[10px] text-indigo-400 font-normal">
              {categories.length} available
            </span>
          </label>
          <div className="grid grid-cols-2 gap-1.5">
            {categories.map((cat) => {
              const isSelected = selectedCategory?.id === cat.id;
              return (
                <button
                  key={cat.id}
                  onClick={() => {
                    setSelectedCategory(cat);
                    if (cat.scenarios?.length) {
                      setSelectedContent(cat.scenarios[0]);
                    }
                  }}
                  className="flex items-center gap-1.5 px-2 py-2 rounded-lg text-left transition-all border"
                  style={{
                    background: isSelected ? '#6366f120' : '#1f293780',
                    borderColor: isSelected ? '#6366f1' : '#374151',
                    color: isSelected ? '#e0e7ff' : '#9ca3af',
                  }}
                >
                  <span className="text-sm">{cat.icon || '📁'}</span>
                  <span className="font-medium truncate text-xs">{cat.label}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Step 2: Content Scenario */}
        <div>
          <label className="block text-[11px] font-semibold text-gray-300 uppercase tracking-wider mb-1.5">
            2. Content Scenario
          </label>
          <div className="space-y-1.5 max-h-44 overflow-y-auto pr-0.5">
            {activeScenarios.map((scenario) => {
              const isSelected = selectedContent?.id === scenario.id;
              return (
                <div
                  key={scenario.id}
                  onClick={() => setSelectedContent(scenario)}
                  className="p-2.5 rounded-lg cursor-pointer border transition-all"
                  style={{
                    background: isSelected ? '#6366f115' : '#1f293750',
                    borderColor: isSelected ? '#6366f1' : '#374151',
                  }}
                >
                  <div className="flex items-start justify-between gap-1 mb-1">
                    <span
                      className="font-semibold text-xs leading-snug"
                      style={{ color: isSelected ? '#818cf8' : '#f3f4f6' }}
                    >
                      {scenario.topic}
                    </span>
                    <Badge variant={scenario.appeal_factor > 0.7 ? 'success' : 'primary'}>
                      {(scenario.appeal_factor * 100).toFixed(0)}% appeal
                    </Badge>
                  </div>
                  <p className="text-[11px] text-gray-400 line-clamp-2 mb-1.5">
                    {scenario.description}
                  </p>
                  <div className="flex flex-wrap gap-1 items-center">
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-gray-800 text-gray-300">
                      {scenario.format}
                    </span>
                    {(scenario.interest_tags || []).slice(0, 3).map((tag) => (
                      <span
                        key={tag}
                        className="text-[10px] text-gray-400 font-mono"
                      >
                        #{tag}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Step 3: Platform / Network Profile */}
        <div>
          <label className="block text-[11px] font-semibold text-gray-300 uppercase tracking-wider mb-1.5">
            3. Network Simulation Profile
          </label>
          <div className="space-y-1.5">
            {profileList.map((prof) => {
              const isSelected = selectedProfile?.id === prof.id;
              const IconComp = PROFILE_ICONS[prof.id] || Layers;
              return (
                <div
                  key={prof.id}
                  onClick={() => setSelectedProfile(prof)}
                  className="p-2 rounded-lg cursor-pointer border transition-all flex items-start gap-2.5"
                  style={{
                    background: isSelected ? '#6366f115' : '#1f293750',
                    borderColor: isSelected ? '#6366f1' : '#374151',
                  }}
                >
                  <div
                    className="p-1.5 rounded shrink-0 mt-0.5"
                    style={{
                      background: isSelected ? '#6366f130' : '#37415140',
                      color: isSelected ? '#818cf8' : '#9ca3af',
                    }}
                  >
                    <IconComp size={14} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between">
                      <span
                        className="font-medium text-xs truncate"
                        style={{ color: isSelected ? '#818cf8' : '#e5e7eb' }}
                      >
                        {prof.label}
                      </span>
                      <span className="text-[10px] text-gray-400 font-mono">
                        P={(prof.base_propagation_prob * 100).toFixed(0)}%
                      </span>
                    </div>
                    <p className="text-[11px] text-gray-400 leading-tight mt-0.5">
                      {prof.description}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Step 4: Demographics Mode */}
        <div>
          <label className="block text-[11px] font-semibold text-gray-300 uppercase tracking-wider mb-1.5">
            4. Demographic Cohort Model
          </label>
          <div className="grid grid-cols-2 gap-1.5 mb-1.5">
            <button
              onClick={() => setDemographicMode('india_weighted')}
              className="px-2.5 py-2 rounded-lg text-left border transition-all"
              style={{
                background:
                  demographicMode === 'india_weighted' ? '#6366f120' : '#1f293760',
                borderColor:
                  demographicMode === 'india_weighted' ? '#6366f1' : '#374151',
              }}
            >
              <div className="font-medium text-xs text-gray-200">
                🇮🇳 India-Weighted
              </div>
              <div className="text-[10px] text-gray-400 mt-0.5">
                Census pyramid sample
              </div>
            </button>
            <button
              onClick={() => setDemographicMode('balanced')}
              className="px-2.5 py-2 rounded-lg text-left border transition-all"
              style={{
                background:
                  demographicMode === 'balanced' ? '#6366f120' : '#1f293760',
                borderColor:
                  demographicMode === 'balanced' ? '#6366f1' : '#374151',
              }}
            >
              <div className="font-medium text-xs text-gray-200">
                ⚖️ Balanced
              </div>
              <div className="text-[10px] text-gray-400 mt-0.5">
                Equal cohort sizes (1/6)
              </div>
            </button>
          </div>
          <div className="flex items-center gap-1.5 text-[10px] text-gray-400">
            <Info size={11} className="shrink-0 text-indigo-400" />
            <span>Synthetic simulation assumptions across 6 cohorts (18+).</span>
          </div>
        </div>

        {/* Step 5: Network & Diffusion Parameters */}
        <div className="space-y-3 pt-1 border-t" style={{ borderColor: '#374151' }}>
          <label className="block text-[11px] font-semibold text-gray-300 uppercase tracking-wider">
            5. Graph & Diffusion Engine
          </label>

          {/* Model Toggle */}
          <div>
            <div className="flex justify-between items-center mb-1 text-[11px]">
              <span className="text-gray-400">Diffusion Algorithm</span>
              <span className="font-mono text-indigo-400 font-medium">
                {diffusionModel === 'IC'
                  ? 'Independent Cascade'
                  : 'Linear Threshold'}
              </span>
            </div>
            <div className="grid grid-cols-2 gap-1.5">
              <button
                onClick={() => setDiffusionModel('IC')}
                className="py-1.5 px-2 rounded border text-xs font-medium text-center transition-all"
                style={{
                  background: diffusionModel === 'IC' ? '#6366f120' : '#1f293750',
                  borderColor: diffusionModel === 'IC' ? '#6366f1' : '#374151',
                  color: diffusionModel === 'IC' ? '#818cf8' : '#9ca3af',
                }}
              >
                IC (Cascade)
              </button>
              <button
                onClick={() => setDiffusionModel('LT')}
                className="py-1.5 px-2 rounded border text-xs font-medium text-center transition-all"
                style={{
                  background: diffusionModel === 'LT' ? '#6366f120' : '#1f293750',
                  borderColor: diffusionModel === 'LT' ? '#6366f1' : '#374151',
                  color: diffusionModel === 'LT' ? '#818cf8' : '#9ca3af',
                }}
              >
                LT (Threshold)
              </button>
            </div>
          </div>

          {/* Nodes slider */}
          <div>
            <div className="flex justify-between items-center mb-1 text-[11px]">
              <span className="text-gray-400">Synthetic Nodes</span>
              <span className="font-mono text-gray-200 font-semibold">{nNodes}</span>
            </div>
            <input
              type="range"
              min={100}
              max={1500}
              step={50}
              value={nNodes}
              onChange={(e) => setNNodes(Number(e.target.value))}
              className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
            />
          </div>

          {/* Seed nodes slider */}
          <div>
            <div className="flex justify-between items-center mb-1 text-[11px]">
              <span className="text-gray-400">Seed Influencers</span>
              <span className="font-mono text-gray-200 font-semibold">{nSeeds}</span>
            </div>
            <input
              type="range"
              min={1}
              max={20}
              step={1}
              value={nSeeds}
              onChange={(e) => setNSeeds(Number(e.target.value))}
              className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
            />
          </div>

          {/* Seed Strategy */}
          <div>
            <label className="block text-[11px] text-gray-400 mb-1">
              Seed Strategy
            </label>
            <div className="grid grid-cols-3 gap-1">
              {[
                { id: 'affinity', label: 'Affinity' },
                { id: 'pagerank', label: 'PageRank' },
                { id: 'random', label: 'Random' },
              ].map((strat) => (
                <button
                  key={strat.id}
                  onClick={() => setSeedStrategy(strat.id)}
                  className="py-1 px-1.5 rounded border text-[11px] font-medium text-center transition-all"
                  style={{
                    background: seedStrategy === strat.id ? '#6366f120' : '#1f293750',
                    borderColor: seedStrategy === strat.id ? '#6366f1' : '#374151',
                    color: seedStrategy === strat.id ? '#818cf8' : '#9ca3af',
                  }}
                >
                  {strat.label}
                </button>
              ))}
            </div>
          </div>

          {/* Advanced: Graph Model Override */}
          <div>
            <label className="block text-[11px] text-gray-400 mb-1">
              Advanced – Graph Model
            </label>
            <select
              value={graphModelOverride || ''}
              onChange={(e) => setGraphModelOverride(e.target.value || null)}
              className="w-full py-1.5 px-2 rounded bg-gray-800 border border-gray-700 text-gray-200 text-xs focus:outline-none focus:border-indigo-500"
            >
              <option value="">Profile Default ({selectedProfile?.graph_type || 'auto'})</option>
              <option value="barabasi_albert">Barabási–Albert (Scale-Free)</option>
              <option value="watts_strogatz">Watts–Strogatz (Small-World)</option>
              <option value="erdos_renyi">Erdős–Rényi (Random)</option>
              <option value="community">Stochastic Block Model (Community)</option>
            </select>
          </div>

          {/* Simulation runs & Seed */}
          <div className="grid grid-cols-2 gap-2">
            <div>
              <div className="flex justify-between items-center mb-1 text-[11px]">
                <span className="text-gray-400">Monte Carlo</span>
                <span className="font-mono text-gray-200">{nRuns}x</span>
              </div>
              <input
                type="range"
                min={1}
                max={10}
                step={1}
                value={nRuns}
                onChange={(e) => setNRuns(Number(e.target.value))}
                className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-indigo-500"
              />
            </div>
            <div>
              <div className="flex justify-between items-center mb-1 text-[11px]">
                <span className="text-gray-400">PRNG Seed</span>
              </div>
              <input
                type="number"
                value={seed}
                onChange={(e) => setSeed(Number(e.target.value) || 0)}
                className="w-full py-1 px-2 rounded bg-gray-800 border border-gray-700 text-gray-200 font-mono text-xs focus:outline-none focus:border-indigo-500"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Error display if any */}
      {error && (
        <div className="p-2.5 mx-3 mb-2 rounded bg-red-950/60 border border-red-800 text-red-200 text-[11px]">
          {error}
        </div>
      )}

      {/* Action Footer */}
      <div
        className="p-3 border-t shrink-0 flex flex-col gap-2"
        style={{ borderColor: '#374151', background: '#0d131f' }}
      >
        <div className="flex gap-2">
          <button
            onClick={generateNetwork}
            disabled={isGenerating || isSimulating || !selectedProfile}
            className="flex-1 py-2 px-3 rounded-lg font-medium text-[11px] text-gray-200 transition-all flex items-center justify-center gap-1.5 border border-gray-700 hover:border-indigo-500 hover:bg-indigo-950/30 disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
            style={{ background: '#1e293b' }}
          >
            {isGenerating ? (
              <>
                <Spinner size="xs" />
                <span>Generating...</span>
              </>
            ) : (
              <>
                <Share2 size={13} className="text-indigo-400" />
                <span>Generate Network</span>
              </>
            )}
          </button>

          {networkId && (
            <div className="flex items-center px-2 py-1 rounded bg-emerald-950/40 border border-emerald-800/60 text-[10px] text-emerald-300 font-mono" title={`Cached network ID: ${networkId}`}>
              ✓ Cached
            </div>
          )}
        </div>

        <button
          onClick={runSimulation}
          disabled={isSimulating || !selectedContent || !selectedProfile}
          className="w-full py-2.5 px-4 rounded-xl font-semibold text-xs tracking-wide text-white transition-all flex items-center justify-center gap-2 shadow-lg disabled:opacity-50 disabled:cursor-not-allowed cursor-pointer"
          style={{
            background: isSimulating
              ? '#4338ca'
              : 'linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)',
            boxShadow: '0 4px 15px rgba(99, 102, 241, 0.35)',
          }}
        >
          {isSimulating ? (
            <>
              <Spinner size="sm" />
              <span>Simulating Diffusion...</span>
            </>
          ) : (
            <>
              <Flame size={15} />
              <span>Run Virality Simulation</span>
            </>
          )}
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
