export const SYLLABUS_UNITS = [
  {
    unit: 1,
    title: 'Graph Theory & Representation',
    color: '#6366f1',
    concepts: [
      {
        name: 'Graph Objects & Representation',
        explanation:
          'A graph G = (V, E) consists of a set of vertices V and edges E connecting pairs of vertices. Graphs can be represented as adjacency matrices, adjacency lists, or edge lists depending on the density and operations required.',
        viralScope: 'ViralScope builds NetworkX directed graphs from simulated user nodes and their follow/interact edges.',
      },
      {
        name: 'Node Types & Edge Types',
        explanation:
          'Nodes can represent users, content, or groups, each with associated attributes. Edges can be directed (follower → followed) or undirected (mutual connection), and weighted by interaction frequency or affinity scores.',
        viralScope: 'Each user node stores age group, interests, and activity level. Edges carry influence probability weights used in IC/LT models.',
      },
      {
        name: 'Adjacency Matrix',
        explanation:
          'An N×N matrix where entry A[i][j] = 1 if an edge exists from node i to node j. Sparse graphs use sparse matrix formats for memory efficiency. Eigenvalues of the adjacency matrix relate to graph spectral properties.',
        viralScope: 'Used internally by NetworkX for centrality computations and to seed the propagation model transition matrices.',
      },
      {
        name: 'NetworkX Library',
        explanation:
          'NetworkX is a Python library for creation, manipulation, and study of the structure, dynamics, and functions of complex networks. It supports directed and undirected graphs with node/edge attributes.',
        viralScope: 'The backend uses NetworkX as the primary graph engine — generating, analyzing, and running simulations on user networks.',
      },
    ],
  },
  {
    unit: 2,
    title: 'Network Models & Degree Distribution',
    color: '#8b5cf6',
    concepts: [
      {
        name: 'Degree Distribution & Power Law',
        explanation:
          'The degree distribution P(k) gives the fraction of nodes with degree k. Social networks exhibit a power-law distribution P(k) ∝ k^(-γ) with γ typically between 2 and 3, indicating a small number of highly connected hubs.',
        viralScope: 'ViralScope plots the degree distribution to verify scale-free properties and identify hub nodes that act as super-spreaders.',
      },
      {
        name: 'Clustering Coefficient',
        explanation:
          'The local clustering coefficient Cᵢ of a node i measures the fraction of its neighbors that are also connected to each other. The global clustering coefficient averages this over all nodes, indicating network transitivity.',
        viralScope: 'High clustering in a community indicates tight-knit groups where content spreads rapidly within the cluster before crossing community boundaries.',
      },
      {
        name: 'Erdős–Rényi (ER) Model',
        explanation:
          'In the G(n, p) model, n nodes are connected by edges independently with probability p. This generates random graphs with a Poisson degree distribution, useful as a null model baseline.',
        viralScope: 'ER graphs serve as a comparison baseline — real social networks exhibit much higher clustering and heavier tails than ER models.',
      },
      {
        name: 'Barabási–Albert (BA) Model',
        explanation:
          'The BA model generates scale-free networks through preferential attachment: new nodes connect to existing nodes with probability proportional to their current degree. This reproduces the power-law degree distribution observed in real networks.',
        viralScope: 'ViralScope uses a modified BA model for the core network skeleton, ensuring the simulated network has realistic influencer hubs.',
      },
      {
        name: 'Watts–Strogatz (WS) Model',
        explanation:
          'Starting with a ring lattice, WS rewires edges with probability β, interpolating between regular lattices (β=0) and random graphs (β=1). At intermediate β, the network exhibits high clustering (like lattices) and short path lengths (like random graphs) — the "small-world" property.',
        viralScope: 'The small-world structure explains why viral content can reach distant parts of a large network in just a few propagation steps.',
      },
    ],
  },
  {
    unit: 3,
    title: 'Centrality, Ranking & Community Detection',
    color: '#06b6d4',
    concepts: [
      {
        name: 'PageRank',
        explanation:
          'PageRank computes the importance of a node based on the quantity and quality of links pointing to it. The iterative formula is: PR(u) = (1-d)/N + d × Σ PR(v)/L(v), where d is the damping factor (~0.85), N is total nodes, and L(v) is the out-degree of neighbor v.',
        viralScope: 'The top 10 PageRank nodes are identified as "Key Influencers." Seeding these nodes maximizes expected propagation reach.',
      },
      {
        name: 'HITS Algorithm',
        explanation:
          'Hyperlink-Induced Topic Search computes two scores per node: Authority (how good a source of information) and Hub (how good at pointing to authoritative sources). They reinforce each other iteratively: auth(u) = Σ hub(v) for all v→u.',
        viralScope: 'HITS authority scores complement PageRank for identifying content amplifiers vs. content creators in the network.',
      },
      {
        name: 'Louvain Community Detection',
        explanation:
          'The Louvain method is a greedy modularity optimization algorithm. It iteratively moves nodes between communities to maximize the modularity score Q = Σ[Aᵢⱼ - kᵢkⱼ/2m]/2m. It runs in O(n log n) making it scalable to large networks.',
        viralScope: 'ViralScope uses Louvain to detect user communities. The Communities graph mode colors nodes by their detected community.',
      },
      {
        name: 'Modularity Score Q',
        explanation:
          'Modularity Q ∈ [-0.5, 1] measures the strength of division of a network into communities. Q > 0.3 typically indicates significant community structure. Q = 0 means no more edges within communities than expected by chance.',
        viralScope: 'The backend reports Q as a network stat. High Q means content spreads in bursts — saturating one community before jumping to another.',
      },
    ],
  },
  {
    unit: 4,
    title: 'Diffusion Models & Cascade Analysis',
    color: '#10b981',
    concepts: [
      {
        name: 'Independent Cascade (IC) Model',
        explanation:
          'In the IC model, at each step an active node u attempts to activate each inactive neighbor v with probability p(u,v). Each attempt is made exactly once. The process continues until no more activations occur.',
        viralScope: 'IC is the default diffusion model in ViralScope. The propagation_history records which nodes were activated in each round.',
      },
      {
        name: 'Linear Threshold (LT) Model',
        explanation:
          'In the LT model, each node v has a threshold θᵥ ∈ [0,1]. Node v becomes active when the sum of influence weights from its active neighbors exceeds θᵥ: Σ w(u,v) ≥ θᵥ. This models social conformity and peer pressure.',
        viralScope: 'The LT toggle switches ViralScope to threshold-based diffusion, producing different cascade patterns — often slower but more stable spreads.',
      },
      {
        name: 'Cascade Analysis',
        explanation:
          'A cascade is the full set of nodes activated from a seed set. Key metrics include cascade size (total activated), cascade depth (max rounds), and cascade width (max newly activated in any single round). The virality score aggregates these metrics.',
        viralScope: 'ViralScope runs n_runs simulations and averages cascade metrics to produce robust virality estimates.',
      },
      {
        name: 'Network Robustness',
        explanation:
          'Robustness measures how well a network maintains connectivity under targeted or random node removal. Scale-free networks are robust against random failures but vulnerable to targeted hub attacks.',
        viralScope: 'Understanding robustness helps identify which influencer removal would most cripple a viral spread — useful for counter-misinformation strategies.',
      },
    ],
  },
  {
    unit: 5,
    title: 'Graph Embeddings & Node2Vec',
    color: '#f59e0b',
    concepts: [
      {
        name: 'Graph Embeddings',
        explanation:
          'Graph embeddings map nodes to low-dimensional dense vectors that preserve structural properties. These vectors can then be used for downstream tasks like node classification, link prediction, and clustering.',
        viralScope: 'Embeddings capture latent user similarity — two users close in embedding space are likely to have similar spread dynamics and content preferences.',
      },
      {
        name: 'Node2Vec Random Walks',
        explanation:
          'Node2Vec generates biased random walks controlled by parameters p (return) and q (in-out). p controls the likelihood of returning to the previous node; q controls whether to explore inward (q<1) or outward (q>1) neighbors, interpolating between BFS and DFS.',
        viralScope: 'Node2Vec embeddings trained on the network help identify structurally similar users who might be targeted for seeding campaigns.',
      },
      {
        name: 'DeepWalk',
        explanation:
          'DeepWalk applies Word2Vec Skip-gram on truncated random walks on the graph, treating node sequences as "sentences." It is Node2Vec with p=1, q=1 (uniform random walks). DeepWalk was the first successful application of language model techniques to graphs.',
        viralScope: 'DeepWalk forms the theoretical basis of Node2Vec. ViralScope uses Node2Vec for more flexible neighborhood exploration.',
      },
      {
        name: 'Skip-gram & Negative Sampling',
        explanation:
          'The Skip-gram model maximizes log P(context | center node) over random walk sequences. Negative sampling approximates the softmax by sampling "noise" node pairs, making training efficient on large graphs.',
        viralScope: 'The embedding training procedure underpins the latent similarity scores displayed in the Node Inspector panel.',
      },
    ],
  },
];

export default SYLLABUS_UNITS;
