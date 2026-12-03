# ViralScope API Documentation

> Base URL: `http://localhost:8000`  
> Interactive docs: `http://localhost:8000/docs` (Swagger UI)

---

## Health

### `GET /api/health`

Returns server status and version.

**Response**
```json
{ "status": "ok", "version": "1.0.0" }
```

---

## Network

### `GET /api/profiles`

Returns all available platform profiles for network generation.

**Response**
```json
[
  {
    "id": "platform_neutral",
    "name": "Platform Neutral",
    "description": "Balanced follow/repost dynamics",
    "graph_type": "barabasi_albert",
    "base_propagation_prob": 0.08,
    "target_r0": 1.1,
    "reciprocity": 0.5
  },
  ...
]
```

---

### `POST /api/network/generate`

Generates and caches a directed social network. Returns a `network_id` for use in `/api/simulations/run`.

**Request Body**
```json
{
  "profile_id": "platform_neutral",
  "n_nodes": 500,
  "demographic_mode": "india_weighted",
  "seed": 42
}
```

**Response**
```json
{
  "network_id": "abc123...",
  "n_nodes": 500,
  "n_edges": 2043,
  "is_directed": true,
  "nodes": [...],
  "edges": [...],
  "metrics": { "density": 0.0082, "avg_degree": 8.17, ... }
}
```

---

## Simulations

### `GET /api/catalog`

Returns all content categories and scenarios from the catalog.

**Response**
```json
[
  {
    "id": "ent_001",
    "name": "Viral Entertainment",
    "category": "entertainment",
    "appeal_factor": 0.85,
    "age_affinity": { "18-24": 0.9, "25-34": 0.75, ... }
  },
  ...
]
```

---

### `POST /api/simulations/run`

Runs IC or LT diffusion simulation. If `network_id` is provided, reuses a cached network.

**Request Body**
```json
{
  "content_id": "ent_001",
  "profile_id": "platform_neutral",
  "n_nodes": 300,
  "demographic_mode": "india_weighted",
  "n_seeds": 5,
  "n_runs": 5,
  "diffusion_model": "IC",
  "seed": 42,
  "network_id": "abc123...",
  "include_extensions": true,
  "threshold_range": [0.2, 0.6],
  "seed_strategy": "affinity"
}
```

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `content_id` | string | required | Content type from catalog |
| `profile_id` | string | required | Platform profile |
| `n_nodes` | int | 500 | Network size |
| `demographic_mode` | string | `"india_weighted"` | `"india_weighted"` or `"balanced"` |
| `n_seeds` | int | 5 | Number of seed nodes |
| `n_runs` | int | 5 | Simulation runs (best run selected) |
| `diffusion_model` | string | `"IC"` | `"IC"` (Independent Cascade) or `"LT"` (Linear Threshold) |
| `seed` | int | 42 | Random seed for reproducibility |
| `network_id` | string | null | Reuse cached network (from `/network/generate`) |
| `include_extensions` | bool | false | Include Louvain, HITS, robustness, etc. |
| `threshold_range` | [float, float] | `[0.2, 0.6]` | LT threshold range |
| `seed_strategy` | string | `"affinity"` | `"affinity"`, `"pagerank"`, or `"random"` |

**Response** (abbreviated)
```json
{
  "run_id": "run_xyz...",
  "request": { ... },
  "content": { ... },
  "profile": { ... },
  "network_data": { "nodes": [...], "edges": [...] },
  "network_metrics": {
    "n_nodes": 300,
    "n_edges": 1240,
    "density": 0.014,
    "avg_degree": 8.3,
    "diameter": 7,
    "avg_clustering": 0.062,
    "communities": [[...], ...],
    "pagerank": { "0": 0.004, ... }
  },
  "virality_result": {
    "score": 42.7,
    "classification": "Medium",
    "components": {
      "reach": 55.2,
      "velocity": 38.1,
      "community_coverage": 40.0,
      "cascade_depth": 35.0
    }
  },
  "top_influencers": [
    { "node": 12, "pagerank": 0.021, "age_group": "25-34", "degree": 42 }
  ],
  "propagation_history": [[...], ...],
  "demographic_distribution": { "18-24": 0.32, "25-34": 0.28, ... },
  "demographic_comparison": { ... },
  "transmission_matrix": { ... },
  "knowledge_graph": { "nodes": [...], "edges": [...] },
  "node2vec_data": {
    "embedding_source": "node2vec",
    "embeddings_2d": [[x, y], ...],
    "role_analysis": { ... }
  },
  "extensions": {
    "louvain_communities": [...],
    "modularity": 0.41,
    "hits": { "hub_scores": {...}, "authority_scores": {...} },
    "girvan_newman_communities": [...],
    "link_prediction": { "auc": 0.76, "predicted_links": [...] },
    "power_law": { "alpha": 2.3, "xmin": 2, "fit_quality": 0.91 },
    "robustness": { "targeted_attack_curve": [...], "random_failure_curve": [...] }
  },
  "simulation_summary": { "best_run_reach": 148, "mean_reach": 132, ... }
}
```

---

### `GET /api/runs/{run_id}/export`

Export a simulation run as JSON or CSV.

**Query Parameters**
- `format`: `json` (default) or `csv`

**Response:** File download (`application/json` or `text/csv`)

---

## Insights

### `POST /api/insights`

Returns textual analysis. Uses Gemini if `GEMINI_API_KEY` is set; falls back to deterministic rule-based text otherwise.

**Query Parameters**
- `run_id`: (string) The run to analyse

**Response**
```json
{
  "summary": "Content achieved Medium virality...",
  "propagation_analysis": "The cascade spread through 3 communities...",
  "age_group_insights": "Young adults (18-24) were the primary spreaders...",
  "community_insights": "Community 2 acted as a bridge...",
  "sna_concepts": "PageRank centrality identified node 12 as the top influencer...",
  "source": "rule_based"
}
```

> `source` is `"gemini"` when the Gemini API was used, `"rule_based"` otherwise.

---

## Syllabus

### `GET /api/syllabus`

Returns all 17 SNA concepts implemented in ViralScope, with the Python symbol where each is implemented.

**Response**
```json
{
  "concepts": [
    {
      "id": "pagerank",
      "name": "PageRank Centrality",
      "category": "Centrality Measures",
      "description": "...",
      "implemented_in": "NetworkAnalyzer.compute_pagerank",
      "status": "implemented"
    },
    ...
  ]
}
```

---

## Reproducibility

> **Identical `seed` + identical request parameters always produce byte-identical responses.**  
> No unseeded randomness is used anywhere in the backend.
