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

  // Data from API
  catalog: null,
  profiles: null,

  // Simulation state
  isGenerating: false,
  isSimulating: false,
  networkData: null,
  simulationResult: null,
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
  setSelectedProfile: (profile) => set({ selectedProfile: profile }),
  setDemographicMode: (mode) => set({ demographicMode: mode }),
  setNNodes: (n) => set({ nNodes: n }),
  setNSeeds: (n) => set({ nSeeds: n }),
  setNRuns: (n) => set({ nRuns: n }),
  setDiffusionModel: (model) => set({ diffusionModel: model }),
  setSeed: (seed) => set({ seed }),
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

  runSimulation: async () => {
    const state = get();
    if (!state.selectedContent || !state.selectedProfile) {
      set({ error: 'Please select a content scenario and platform profile first.' });
      return;
    }

    set({ isSimulating: true, error: null, simulationResult: null, insights: null });

    try {
      const params = {
        content_id: state.selectedContent?.id || state.selectedContent,
        profile_id: state.selectedProfile?.id || state.selectedProfile,
        demographic_mode: state.demographicMode,
        n_nodes: state.nNodes,
        n_seeds: state.nSeeds,
        n_runs: state.nRuns,
        diffusion_model: state.diffusionModel,
        seed: state.seed,
      };

      const res = await api.runSimulation(params);
      set({
        simulationResult: res.data,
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
      const res = await api.getInsights(state.simulationResult);
      set({ insights: res.data });
    } catch (err) {
      set({ error: 'Failed to load insights. Try again.' });
    }
  },
}));

export default useSimulationStore;
