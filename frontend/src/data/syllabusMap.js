/**
 * syllabusMap.js — Verified SNA Syllabus Reference for ViralScope.
 *
 * Every concept maps to an actual implementation in the Python backend,
 * with verified file/function references, purpose explanations, implementation
 * status, and live value keys.
 */

export const SYLLABUS_UNITS = [
  {
    unit: 1,
    title: 'Graph Theory & Representation',
    color: '#6366f1',
    concepts: [
      {
        id: 'u1_graph_rep',
        name: 'Directed Graph Representation (nx.DiGraph)',
        explanation:
          'A directed graph G=(V,E) where edge u→v specifies that node v can receive content transmissions originating from or relayed by node u. Stored as adjacency lists with edge attributes.',
        implemented_in: 'backend/engines/network_generator.py::NetworkGenerator.generate',
        why_used:
          'Accurately represents asymmetric social media relationships (e.g., Twitter/X followers) where information cascade directions flow from sharer to follower.',
        status: 'Implemented',
        live_value_key: 'network_metrics.n_nodes',
        formatValue: (v, run) =>
          run?.network_metrics
            ? `${run.network_metrics.n_nodes} nodes, ${run.network_metrics.n_edges} directed edges (reciprocity: ${Math.round((run.network_metrics.reciprocity || 0) * 100)}%)`
            : null,
      },
      {
        id: 'u1_heterogeneous_kg',
        name: 'Heterogeneous Knowledge Graph',
        explanation:
          'A multi-relational network integrating 4 entity node types (user, content, topic, community) connected by 5 typed relations (connected_to, shares, influences, belongs_to, related_to).',
        implemented_in: 'backend/routers/simulations.py::_build_knowledge_graph',
        why_used:
          'Connects user behavioral profiles with semantic content attributes and collective community structures for holistic cascade reasoning.',
        status: 'Implemented',
        live_value_key: 'knowledge_graph',
        formatValue: (v, run) =>
          run?.knowledge_graph?.nodes
            ? `${run.knowledge_graph.nodes.length} entities, ${run.knowledge_graph.edges.length} multi-type relations`
            : null,
      },
      {
        id: 'u1_adjacency_density',
        name: 'Graph Density & Sparsity',
        explanation:
          'Graph density is the ratio of realized edges to total possible directed edges: |E| / (|V|(|V|-1)). Sparse graphs have density << 0.05.',
        implemented_in: 'backend/engines/network_analysis.py::NetworkAnalyzer.compute_metrics',
        why_used:
          'Realistic online social networks are sparse. Tracking density ensures simulated connectivity remains within empirical social boundaries.',
        status: 'Implemented',
        live_value_key: 'network_metrics.density',
        formatValue: (v, run) =>
          run?.network_metrics?.density != null
            ? `${(run.network_metrics.density * 100).toFixed(2)}%`
            : null,
      },
    ],
  },
  {
    unit: 2,
    title: 'Network Models & Degree Distribution',
    color: '#8b5cf6',
    concepts: [
      {
        id: 'u2_power_law',
        name: 'Scale-Free Degree Distribution & Power Law',
        explanation:
          'Empirical power-law estimation P(k) ∝ k^(-α) calculated via continuous Clauset-Shalizi-Newman Maximum Likelihood Estimation (MLE).',
        implemented_in: 'backend/engines/extensions.py::compute_power_law_fit',
        why_used:
          'Characterizes the presence of extreme super-spreader hubs that disproportionately accelerate cascade reach in scale-free networks.',
        status: 'Implemented',
        live_value_key: 'extensions.power_law.alpha',
        formatValue: (v, run) =>
          run?.extensions?.power_law?.alpha != null
            ? `Estimated α = ${run.extensions.power_law.alpha} (k_min = ${run.extensions.power_law.k_min})`
            : null,
      },
      {
        id: 'u2_clustering',
        name: 'Clustering Coefficient & Triadic Closure',
        explanation:
          'Mean local clustering C_avg measures the proportion of a node’s neighbor pairs that are mutually linked, quantifying local transitivity.',
        implemented_in: 'backend/engines/network_analysis.py::NetworkAnalyzer.compute_metrics',
        why_used:
          'High clustering generates echo chambers and cohesive circles that facilitate localized viral saturation before boundary crossings.',
        status: 'Implemented',
        live_value_key: 'network_metrics.avg_clustering',
        formatValue: (v, run) =>
          run?.network_metrics?.avg_clustering != null
            ? `C_avg = ${run.network_metrics.avg_clustering.toFixed(4)}`
            : null,
      },
      {
        id: 'u2_ba_model',
        name: 'Barabási–Albert Preferential Attachment',
        explanation:
          'Generates scale-free network topologies via rich-get-richer attachment where new nodes link with probability proportional to node degree.',
        implemented_in: 'backend/engines/network_generator.py::NetworkGenerator._generate_barabasi_albert',
        why_used:
          'Replicates the organic emergence of mega-influencers and power-law degree tails found in modern social platforms.',
        status: 'Implemented',
        live_value_key: 'network_metrics.avg_degree',
        formatValue: (v, run) =>
          run?.profile?.graph_type
            ? `Graph archetype: ${run.profile.graph_type} (avg degree: ${run.network_metrics?.avg_degree?.toFixed(1)})`
            : null,
      },
      {
        id: 'u2_ws_model',
        name: 'Watts–Strogatz Small-World Model',
        explanation:
          'Interpolates between ordered lattice clustering and random shortcuts via rewiring probability β, demonstrating the small-world phenomenon.',
        implemented_in: 'backend/engines/network_generator.py::NetworkGenerator._generate_watts_strogatz',
        why_used:
          'Produces short characteristic path lengths alongside high triad clustering, explaining rapid global message reach.',
        status: 'Implemented',
        live_value_key: 'network_metrics.avg_clustering',
        formatValue: (v, run) =>
          run?.network_metrics?.avg_clustering != null
            ? `Clustering = ${run.network_metrics.avg_clustering.toFixed(3)}`
            : null,
      },
    ],
  },
  {
    unit: 3,
    title: 'Centrality, Ranking & Community Detection',
    color: '#06b6d4',
    concepts: [
      {
        id: 'u3_pagerank',
        name: 'PageRank Directed Centrality',
        explanation:
          'Stationary distribution of a random surfer on the directed graph with damping factor d=0.85, weighting incoming links by source authority.',
        implemented_in: 'backend/engines/network_analysis.py::NetworkAnalyzer.compute_pagerank',
        why_used:
          'Pinpoints topologically dominant nodes for strategic influencer seeding to maximize diffusion cascades.',
        status: 'Implemented',
        live_value_key: 'top_influencers',
        formatValue: (v, run) =>
          run?.top_influencers?.[0]
            ? `Top node #${run.top_influencers[0].node_id} (PR: ${run.top_influencers[0].pagerank.toFixed(5)})`
            : null,
      },
      {
        id: 'u3_hits',
        name: 'HITS Algorithm (Authorities & Hubs)',
        explanation:
          'Hyperlink-Induced Topic Search iteratively computes dual Hub (disseminator) and Authority (source) scores, checking correlation with PageRank.',
        implemented_in: 'backend/engines/extensions.py::compute_hits',
        why_used:
          'Disentangles content creators from viral broadcasters and correlates them with PageRank rankings.',
        status: 'Extension',
        live_value_key: 'extensions.hits',
        formatValue: (v, run) =>
          run?.extensions?.hits?.pagerank_authority_correlation != null
            ? `PR-Authority correlation r = ${run.extensions.hits.pagerank_authority_correlation.toFixed(3)}`
            : null,
      },
      {
        id: 'u3_louvain',
        name: 'Louvain Modularity Maximization',
        explanation:
          'Scalable greedy optimization of Newman’s modularity metric Q with resolution tuning, detecting non-overlapping community partitions in O(N log N).',
        implemented_in: 'backend/engines/extensions.py::compute_louvain_communities',
        why_used:
          'Identifies structural community partitions that act as homophilic enclaves during viral diffusion.',
        status: 'Implemented',
        live_value_key: 'extensions.louvain.louvain_modularity',
        formatValue: (v, run) =>
          run?.extensions?.louvain?.louvain_modularity != null
            ? `Louvain Q = ${run.extensions.louvain.louvain_modularity.toFixed(3)} (${run.extensions.louvain.louvain_count} communities)`
            : null,
      },
      {
        id: 'u3_girvan_newman',
        name: 'Girvan–Newman Divisive Partitioning',
        explanation:
          'Hierarchical divisive community detection iteratively calculating edge-betweenness centrality and severing bridge edges; benchmarked against Louvain.',
        implemented_in: 'backend/engines/extensions.py::compute_girvan_newman',
        why_used:
          'Provides an exact divisive benchmark on induced subgraphs, validating heuristic Louvain clusters via Normalized Mutual Information (NMI).',
        status: 'Extension',
        live_value_key: 'extensions.girvan_newman',
        formatValue: (v, run) =>
          run?.extensions?.girvan_newman?.nmi_with_louvain != null
            ? `Agreement with Louvain NMI = ${run.extensions.girvan_newman.nmi_with_louvain.toFixed(3)} (best Q = ${run.extensions.girvan_newman.best_modularity})`
            : null,
      },
    ],
  },
  {
    unit: 4,
    title: 'Diffusion Models & Cascade Analysis',
    color: '#10b981',
    concepts: [
      {
        id: 'u4_ic_model',
        name: 'Independent Cascade (IC) Model',
        explanation:
          'Stochastic epidemic spreading where each newly activated node gets a single attempt to activate each out-neighbor v with calibrated probability p_uv.',
        implemented_in: 'backend/engines/diffusion_engine.py::DiffusionEngine.run_independent_cascade',
        why_used:
          'Serves as the primary transmission engine modeling word-of-mouth diffusion over directed social links.',
        status: 'Implemented',
        live_value_key: 'simulation_summary.mean_activated',
        formatValue: (v, run) =>
          run?.simulation_summary?.mean_activated != null
            ? `Mean reach: ${run.simulation_summary.mean_activated.toFixed(1)} ± ${run.simulation_summary.std_activated?.toFixed(1)} nodes`
            : null,
      },
      {
        id: 'u4_lt_model',
        name: 'Linear Threshold (LT) Model',
        explanation:
          'Threshold-based diffusion where an inactive node triggers when cumulative incoming neighbor influence exceeds its internal threshold θ_v ∈ [0,1].',
        implemented_in: 'backend/engines/diffusion_engine.py::DiffusionEngine.run_linear_threshold',
        why_used:
          'Models collective peer pressure, complex contagion, and social conformity with strictly normalized incoming weights.',
        status: 'Implemented',
        live_value_key: 'virality_result.score',
        formatValue: (v, run) =>
          run?.virality_result?.score != null
            ? `Virality Index: ${run.virality_result.score.toFixed(1)}/100 (${run.virality_result.classification})`
            : null,
      },
      {
        id: 'u4_robustness',
        name: 'Network Robustness & Targeted Hub Attacks',
        explanation:
          'Measures giant connected component fragmentation and cascade degradation after removing 5%, 10%, 20% of hubs (Degree, PageRank) versus random nodes.',
        implemented_in: 'backend/engines/extensions.py::compute_robustness_analysis',
        why_used:
          'Evaluates platform vulnerability to influencer loss and informs counter-misinformation de-platforming strategies.',
        status: 'Extension',
        live_value_key: 'extensions.robustness',
        formatValue: (v, run) => {
          const res = run?.extensions?.robustness?.results;
          if (!res || res.length < 2) return null;
          const prHub10 = res.find((r) => r.strategy === 'pagerank_hubs' && r.fraction === 0.1);
          const rand10 = res.find((r) => r.strategy === 'random' && r.fraction === 0.1);
          return prHub10 && rand10
            ? `At 10% removal: Random giant = ${(rand10.remaining_giant_ratio * 100).toFixed(0)}%, PR hub giant = ${(prHub10.remaining_giant_ratio * 100).toFixed(0)}%`
            : null;
        },
      },
    ],
  },
  {
    unit: 5,
    title: 'Graph Embeddings & Representation Learning',
    color: '#f59e0b',
    concepts: [
      {
        id: 'u5_node2vec',
        name: 'Node2Vec Biased Random Walks',
        explanation:
          'Second-order random walks guided by return parameter p and in-out parameter q, interpolating between BFS (micro-structure) and DFS (macro-homophily).',
        implemented_in: 'backend/engines/node2vec_module.py::Node2VecModule.fit',
        why_used:
          'Captures latent structural equivalence and community cohesion into dense continuous vectors.',
        status: 'Implemented',
        live_value_key: 'node2vec_data.embedding_source',
        formatValue: (v, run) =>
          run?.node2vec_data?.embedding_source
            ? `Source: ${run.node2vec_data.embedding_source} (dims: ${run.node2vec_data.embedding_params?.dimensions || 64}, walks: ${run.node2vec_data.embedding_params?.num_walks || 10})`
            : null,
      },
      {
        id: 'u5_link_prediction',
        name: 'Topological Link Prediction & Held-Out AUC',
        explanation:
          'Predicts prospective interaction links using Jaccard and Adamic-Adar neighborhood overlap metrics, evaluated via ROC-AUC on a 10% held-out test sample.',
        implemented_in: 'backend/engines/extensions.py::compute_link_prediction',
        why_used:
          'Assesses topological predictability and generates intelligent connection recommendations for top influencers.',
        status: 'Extension',
        live_value_key: 'extensions.link_prediction',
        formatValue: (v, run) =>
          run?.extensions?.link_prediction?.held_out_auc != null
            ? `Held-out edge AUC = ${run.extensions.link_prediction.held_out_auc.toFixed(3)}`
            : null,
      },
      {
        id: 'u5_role_analysis',
        name: 'Structural Role Analysis via Latent Clustering',
        explanation:
          'K-means clustering on Node2Vec embeddings cross-referenced with degree/betweenness to categorize nodes into functional archetypes: hubs, bridges, and periphery.',
        implemented_in: 'backend/engines/node2vec_module.py::Node2VecModule.compute_role_analysis',
        why_used:
          'Discovers functional behavioral roles that govern information flow across topological boundaries.',
        status: 'Implemented',
        live_value_key: 'node2vec_data.role_analysis',
        formatValue: (v, run) =>
          run?.node2vec_data?.role_analysis?.nmi != null
            ? `Cluster-community NMI = ${run.node2vec_data.role_analysis.nmi.toFixed(3)}`
            : null,
      },
    ],
  },
];

export default SYLLABUS_UNITS;
