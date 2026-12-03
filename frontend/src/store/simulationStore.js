import { create } from 'zustand';
import { api } from '../api/client';

const useSimulationStore = create((set, get) => ({
  // Selections
  selectedCategory: null,
  selectedContent: null,
  selectedProfile: null,
  demographicMode: 'india_weighted',
  nNodes: 500,
  nSeeds: 5,
  nRuns: 5,
  diffusionModel: 'IC',
  seed: 42,
  seedStrategy: 'affinity',
  graphModelOverride: null,

  // Data from API
  catalog: null,
  profiles: null,

  // Simulation state
  isGenerating: false,
  isSimulating: false,
  networkId: null,
  networkData: null,
  simulationResult: null,
  currentRun: null,
  insights: null,

  // UI state
  graphMode: 'network',
  selectedNode: null,
  filterAgeGroup: null,
  activeTab: 'graph',

  // Error
  error: null,

  // Setters
  setSelectedCategory: (cat) => set({ selectedCategory: cat, selectedContent: null }),
  setSelectedContent: (content) => set({ selectedContent: content }),
  setSelectedProfile: (profile) => set({ selectedProfile: profile, networkId: null }),
  setDemographicMode: (mode) => set({ demographicMode: mode, networkId: null }),
  setNNodes: (n) => set({ nNodes: n, networkId: null }),
  setNSeeds: (n) => set({ nSeeds: n }),
  setNRuns: (n) => set({ nRuns: n }),
  setDiffusionModel: (model) => set({ diffusionModel: model }),
  setSeed: (seed) => set({ seed, networkId: null }),
  setSeedStrategy: (strategy) => set({ seedStrategy: strategy }),
  setGraphModelOverride: (model) => set({ graphModelOverride: model, networkId: null }),
  setGraphMode: (mode) => set({ graphMode: mode }),
  setSelectedNode: (node) => set({ selectedNode: node }),
  setFilterAgeGroup: (group) => set({ filterAgeGroup: group }),
  setActiveTab: (tab) => set({ activeTab: tab }),
  setError: (error) => set({ error }),
  clearError: () => set({ error: null }),

  // Async actions
  loadInitialData: async () => {
    try {
      set({ error: null });
      const [catalogRes, profilesRes] = await Promise.all([
        api.getCatalog(),
        api.getProfiles(),
      ]);
      set({
        catalog: catalogRes.data,
        profiles: profilesRes.data,
      });
    } catch (err) {
      set({
        error: 'Failed to load initial data. Make sure the backend is running at http://localhost:8000',
      });
    }
  },

  generateNetwork: async () => {
    const state = get();
    const profile = state.selectedProfile || state.profiles?.profiles?.[0];
    if (!profile) {
      set({ error: 'Please select a profile first.' });
      return;
    }
    set({ isGenerating: true, error: null });
    try {
      const res = await api.generateNetwork({
        profile_id: profile.id || profile,
        n_nodes: state.nNodes,
        demographic_mode: state.demographicMode,
        seed: state.seed,
        graph_model_override: state.graphModelOverride || undefined,
      });
      set({
        networkId: res.data.network_id,
        networkData: res.data.network_data,
        isGenerating: false,
      });
      return res.data;
    } catch (err) {
      set({
        isGenerating: false,
        error: err.response?.data?.detail || 'Network generation failed. Make sure the backend is running.',
      });
    }
  },

  runSimulation: async () => {
    const state = get();
    if (!state.selectedContent || !state.selectedProfile) {
      // Auto-select defaults for demo run
      const catalog = state.catalog;
      const profiles = state.profiles;
      if (!catalog || !profiles) {
        set({ error: 'Please select a content scenario and platform profile first.' });
        return;
      }
      const firstContent = catalog.categories?.[0]?.scenarios?.[0];
      const firstProfile = profiles.profiles?.[0];
      if (!firstContent || !firstProfile) {
        set({ error: 'Please select a content scenario and platform profile first.' });
        return;
      }
      set({ selectedContent: firstContent, selectedProfile: firstProfile });
    }

    set({ isSimulating: true, error: null, simulationResult: null, currentRun: null, insights: null });

    try {
      const st = get();
      const params = {
        content_id: st.selectedContent?.id || st.selectedContent,
        profile_id: st.selectedProfile?.id || st.selectedProfile,
        demographic_mode: st.demographicMode,
        n_nodes: st.nNodes,
        n_seeds: st.nSeeds,
        n_runs: st.nRuns,
        diffusion_model: st.diffusionModel,
        seed: st.seed,
        seed_strategy: st.seedStrategy,
        graph_model_override: st.graphModelOverride || undefined,
        network_id: st.networkId || undefined,
        include_extensions: true,
      };

      const res = await api.runSimulation(params);
      set({
        simulationResult: res.data,
        currentRun: res.data,
        networkData: res.data.network_data,
        isSimulating: false,
      });
    } catch (err) {
      set({
        isSimulating: false,
        error: err.response?.data?.detail || 'Simulation failed. Check that the backend is running.',
      });
    }
  },

  loadInsights: async () => {
    const state = get();
    if (!state.simulationResult) return;

    set({ insights: null, error: null });

    try {
      // D11 fix: send compact summary_for_insights payload, not full result
      const compact = state.simulationResult.summary_for_insights || {
        content: state.simulationResult.content,
        network_metrics: state.simulationResult.network_metrics,
        virality_result: state.simulationResult.virality_result,
        demographic_comparison: state.simulationResult.demographic_comparison,
        simulation_summary: state.simulationResult.simulation_summary,
      };
      const res = await api.getInsights(compact);
      set({ insights: res.data });
    } catch (err) {
      set({ error: 'Failed to load insights. Try again.' });
    }
  },
}));

export default useSimulationStore;
