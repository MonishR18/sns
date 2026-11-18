import useSimulationStore from '../store/simulationStore';

export const useSimulation = () => {
  const store = useSimulationStore();

  return {
    // State
    selectedCategory: store.selectedCategory,
    selectedContent: store.selectedContent,
    selectedProfile: store.selectedProfile,
    demographicMode: store.demographicMode,
    nNodes: store.nNodes,
    nSeeds: store.nSeeds,
    nRuns: store.nRuns,
    diffusionModel: store.diffusionModel,
    seed: store.seed,
    catalog: store.catalog,
    profiles: store.profiles,
    isGenerating: store.isGenerating,
    isSimulating: store.isSimulating,
    networkData: store.networkData,
    simulationResult: store.simulationResult,
    insights: store.insights,
    graphMode: store.graphMode,
    selectedNode: store.selectedNode,
    filterAgeGroup: store.filterAgeGroup,
    activeTab: store.activeTab,
    error: store.error,

    // Actions
    setSelectedCategory: store.setSelectedCategory,
    setSelectedContent: store.setSelectedContent,
    setSelectedProfile: store.setSelectedProfile,
    setDemographicMode: store.setDemographicMode,
    setNNodes: store.setNNodes,
    setNSeeds: store.setNSeeds,
    setNRuns: store.setNRuns,
    setDiffusionModel: store.setDiffusionModel,
    setSeed: store.setSeed,
    setGraphMode: store.setGraphMode,
    setSelectedNode: store.setSelectedNode,
    setFilterAgeGroup: store.setFilterAgeGroup,
    setActiveTab: store.setActiveTab,
    setError: store.setError,
    clearError: store.clearError,
    loadInitialData: store.loadInitialData,
    runSimulation: store.runSimulation,
    loadInsights: store.loadInsights,
  };
};

export default useSimulation;
