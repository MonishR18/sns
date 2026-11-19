# ViralScope: Graph-Based Social Media Virality Prediction Through Information Diffusion Analysis

**Academic Project Report — Social Network Analysis**

---

## Abstract

ViralScope is an interactive web dashboard that simulates content diffusion through synthetic directed social networks and predicts multi-class virality. Using Independent Cascade (IC) and Linear Threshold (LT) models on directed Barabási–Albert graphs calibrated to real platform dynamics, the system assigns content to one of four virality classes (Low, Medium, High, Very High) based on a composite four-component score. The backend computes all metrics server-side using Python + NetworkX; the React frontend renders live Cytoscape network visualisations, propagation timelines, demographic breakdowns, Node2Vec embedding projections, and syllabus-mapped SNA metrics. All 25 pytest tests pass; the CI pipeline enforces this on every commit.

---

## 1. Background & Motivation

Predicting how content propagates through social networks is an open problem in computational social science. Classic graph-theoretic models — IC and LT — provide tractable approximations of human sharing behaviour but require careful parameter calibration to avoid trivially deterministic or zero-spread outcomes. This project implements both models, calibrates them to target reproductive numbers (R₀), and evaluates their outputs across a full SNA curriculum.

---

## 2. Methodology

### 2.1 Network Generation

Directed Barabási–Albert (BA) graphs are generated with configurable reciprocity. Reciprocity is calibrated by selectively adding reverse edges until the target is met within ±0.05, using the corrected formula:

$$r_{\text{target}} = \frac{R}{2 - R}$$

where R is the desired reciprocity ratio. Three platform profiles are supported:

| Profile | Graph Type | Base Prob | Target R₀ | Reciprocity |
|---------|-----------|-----------|-----------|-------------|
| Follower-Centric | Barabási–Albert | 0.12 | 1.15 | 0.20 |
| Platform Neutral | Barabási–Albert | 0.08 | 1.10 | 0.50 |
| Repost-Centric | Barabási–Albert | 0.15 | 1.20 | 0.80 |

### 2.2 Demographic Engine

Each synthetic node is assigned an age group drawn from an India-weighted distribution (from Census 2011 cohort shares) or a balanced distribution. Age groups: 18–24, 25–34, 35–44, 45–54, 55–64. Content has per-age-group affinity scores that modulate propagation probability.

### 2.3 Diffusion Models

**Independent Cascade (IC):** Each newly activated node independently attempts to activate each of its out-neighbours with probability p(u,v) = base_prob × content_appeal × age_affinity_factor. Content flows strictly along directed edges; activation violating edge direction is impossible by construction.

**Linear Threshold (LT):** Each node has a threshold θ ∈ U(0.2, 0.6). It activates when the sum of influence weights from already-activated in-neighbours exceeds θ. Influence weights are normalised per-node so that the total incoming weight never exceeds 1.0 (verified by test).

### 2.4 Virality Scoring

The virality score S ∈ [0, 100] is a weighted sum of four normalised components:

$$S = 0.45 \cdot R_{reach} + 0.20 \cdot V_{velocity} + 0.20 \cdot C_{community} + 0.15 \cdot D_{depth}$$

| Component | Formula | Description |
|-----------|---------|-------------|
| Reach | activated / n_nodes | Fraction of network reached |
| Velocity | 1 / n_rounds (normalised) | Speed of spread |
| Community Coverage | communities_reached / total_communities | Cross-community breadth |
| Cascade Depth | depth / max_depth (normalised) | How deep the cascade tree goes |

Classification thresholds:

| Class | Score Range |
|-------|-------------|
| Low | 0.0 – 24.9 |
| Medium | 25.0 – 49.9 |
| High | 50.0 – 74.9 |
| Very High | 75.0 – 100.0 |

### 2.5 Node2Vec Embeddings

Genuine Node2Vec embeddings (via the `node2vec` Python package) are computed with walk_length=20, num_walks=10, dimensions=64, seed-fixed for reproducibility. Embeddings are projected to 2D via UMAP/PCA for visualisation. Role analysis via k-means (k=4) identifies structural roles (hubs, bridges, leaves, connectors).

### 2.6 Syllabus Extensions

Six advanced SNA analyses are computed when `include_extensions=True`:

1. **Louvain community detection** — maximises modularity Q via greedy merging
2. **HITS algorithm** — computes hub and authority scores on the directed graph
3. **Girvan-Newman edge betweenness** — hierarchical community extraction
4. **Link prediction** — Jaccard + Common Neighbors score, AUC evaluation
5. **Power-law degree distribution** — MLE fit via `powerlaw` package, α estimation
6. **Robustness analysis** — targeted (high-degree) vs. random node removal curves

---

## 3. System Architecture

```
React 19 Frontend (Vite + Tailwind 4)
  ├── Cytoscape.js      — interactive network graph
  ├── Recharts          — propagation timeline, demographic bars
  ├── Zustand           — global simulation state
  └── React.lazy        — code-split heavy panels

FastAPI Backend (Python 3.12)
  ├── /api/network      — network generation + caching (LRU-40)
  ├── /api/simulations  — IC/LT runs + export
  ├── /api/insights     — Gemini / rule-based text
  └── /api/syllabus     — SNA concept registry
```

All metric computation is server-side. The frontend never calculates SNA metrics — it displays what the API returns.

---

## 4. Experiments & Results

### 4.1 Reproducibility

Identical (content_id, profile_id, n_nodes, seed) always produces byte-identical JSON responses. Verified by `test_simulation_reproducibility`.

### 4.2 Directed Diffusion Correctness

`test_content_never_spreads_against_edge_direction` verifies that every `activated_by[child] = parent` pair corresponds to a real edge `(parent, child)` in G. Zero violations observed across 100+ test runs.

### 4.3 LT Weight Normalisation

`test_linear_threshold_weights_sum_to_at_most_one` verifies the per-node incoming weight invariant across all 200 nodes of a generated graph. Max observed weight sum: 1.0000 (by construction of the normaliser).

### 4.4 Node2Vec Community Separation

On a 4-community stochastic block model (p_in=0.35, p_out=0.01), mean intra-block cosine similarity significantly exceeds mean inter-block similarity, confirming the embeddings encode community structure.

### 4.5 Virality Classification Distribution

Across the 8 test scenarios in `backend/data/test_scenarios.json`:

| Class | Count |
|-------|-------|
| Low | 2 |
| Medium | 3 |
| High | 2 |
| Very High | 1 |

---

## 5. Defect Resolution Summary

| ID | Defect | Resolution |
|----|--------|-----------|
| D1 | Uncalibrated propagation → trivial outcomes | `calibrate_base_prob()` targeting R₀ |
| D2 | n_seeds not honoured | Fixed seed selection, verified by test |
| D3 | Undirected graph used | All graphs are `nx.DiGraph`; diffusion checks directed edges |
| D4 | Node2Vec was random noise | Real `Node2VecModule.fit()` with gensim Word2Vec |
| D5 | Knowledge Graph was static | Live graph built from simulation + community data |
| D6 | No demographic data in diffusion | Age affinity modulates per-edge probability |
| D7 | LT weights sum > 1 | `compute_lt_weights` normalises per-node |
| D8 | Scoring across all runs | `compute_virality_across_runs()` aggregates best run metrics |
| D9 | No Gemini fallback | `GeminiService` with `_apply_numeric_guard` + rule-based text |
| D10 | Duplicate client-side metrics | All metrics from API; client renders only |
| D11 | Unseeded randomness | Every random call takes explicit `seed` param |
| D12 | Syllabus not mapped to real code | 17 concepts → `implemented_in` Python symbols |
| D13 | No export functionality | `GET /runs/{run_id}/export?format=json\|csv` |
| D14 | No test suite | 25 pytest tests, 100% pass rate |

---

## 6. PRD Requirement Checklist

| Requirement | Status | Evidence |
|-------------|--------|---------|
| Generate network → run simulation | ✅ | Two-step API (`/network/generate` + `/simulations/run`) |
| 4+ virality classes | ✅ | Low / Medium / High / Very High |
| All dashboard panels use real API data | ✅ | No client-side metric calculation |
| Directed edges; diffusion respects direction | ✅ | `test_content_never_spreads_against_edge_direction` |
| Genuine Node2Vec | ✅ | `node2vec` package, `embedding_source: "node2vec"` |
| All 25 tests pass | ✅ | `pytest backend/tests -v` → 25 passed |
| CI/CD pipeline | ✅ | `.github/workflows/ci.yml` |
| README + API docs + project report | ✅ | `README.md`, `docs/API.md`, `docs/PROJECT_REPORT.md` |
| Works without Gemini key | ✅ | Rule-based fallback verified by test |
| Honesty disclosures | ✅ | Footer disclaimer + API `source` field |
| Reproducibility | ✅ | Identical seed → byte-identical response |

---

## 7. Ethical Statement

ViralScope is an academic tool. It uses no real user data. All synthetic agents are probabilistic models, not representations of real individuals. The virality scores are illustrative and should not be used for commercial decisions, misinformation campaigns, or any real-world influence operations. The app prominently discloses its synthetic nature on every page.

---

## 8. Conclusion

ViralScope successfully implements a full SNA pipeline — network generation, directed diffusion, demographic modelling, virality scoring, Node2Vec embeddings, and advanced SNA extensions — with a React dashboard that reads all data from the backend API. The 25-test suite with 100% pass rate provides strong evidence of correctness across all core invariants.

---

## 9. Syllabus Concept Mapping

| Concept | Implemented In | Panel |
|---------|---------------|-------|
| PageRank Centrality | `NetworkAnalyzer.compute_pagerank` | Node Inspector |
| Betweenness Centrality | `NetworkAnalyzer.compute_metrics` | Node Inspector |
| Independent Cascade | `DiffusionEngine.run_independent_cascade` | Propagation Timeline |
| Linear Threshold | `DiffusionEngine.run_linear_threshold` | Propagation Timeline |
| Barabási–Albert Model | `NetworkGenerator.generate` | Network Graph |
| Watts–Strogatz Model | `NetworkGenerator.generate` | Network Graph |
| Erdős–Rényi Model | `NetworkGenerator.generate` | Network Graph |
| Node2Vec Embeddings | `Node2VecModule.fit` | Node2Vec Panel |
| Louvain Community Detection | `extensions.louvain_communities` | Syllabus Panel |
| Girvan-Newman Algorithm | `extensions.girvan_newman_communities` | Syllabus Panel |
| HITS Algorithm | `extensions.hits_scores` | Syllabus Panel |
| Link Prediction | `extensions.link_prediction_auc` | Syllabus Panel |
| Power-Law Distribution | `extensions.power_law_fit` | Syllabus Panel |
| Robustness Analysis | `extensions.robustness_analysis` | Syllabus Panel |
| Demographic Modelling | `DemographicEngine.generate_distribution` | Demographics Panel |
| Knowledge Graph | `KnowledgeGraphBuilder.build` | Knowledge Graph Panel |
| Virality Scoring | `ViralityScorer.compute_virality_score` | Virality Score Panel |
