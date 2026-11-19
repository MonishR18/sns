# ViralScope

> **Graph-Based Social Media Virality Prediction Through Information Diffusion Analysis**

ViralScope is an academic SNA (Social Network Analysis) dashboard built as a final-year project. It simulates how content spreads through synthetic directed social networks using Independent Cascade (IC) and Linear Threshold (LT) models, computes multi-dimensional virality scores, and surfaces SNA insights including Node2Vec embeddings, community detection, HITS, and robustness analysis.

> ⚠️ **Academic Disclaimer:** ViralScope uses **synthetic networks** modelled after real-world graph topologies. All "users" are simulated agents. Results are illustrative — they do **not** represent real social media data, real user behaviour, or guaranteed virality metrics. The app works fully without a Gemini API key; AI insights fall back to deterministic rule-based text automatically.

---

## Screenshots

| Dashboard | Syllabus Panel |
|-----------|---------------|
| _(add screenshot here)_ | _(add screenshot here)_ |

---

## Architecture

```
frontend/   React 19 + Vite + Tailwind 4 + Cytoscape.js + Recharts
backend/    FastAPI + NetworkX + Node2Vec + python-louvain + scipy
```

```
Client (React)
  │  POST /api/network/generate  →  returns network_id + graph JSON
  │  POST /api/simulations/run   →  network_id, params → full simulation result
  │  GET  /api/simulations/runs/{run_id}/export?format=json|csv
  │  GET  /api/syllabus          →  17 SNA concepts with live metrics
  │  GET  /api/insights          →  Gemini or rule-based textual insights
  └──────────────────────────────────────────────────────────────────
FastAPI backend
  ├── engines/
  │   ├── network_generator.py    Directed BA/WS/ER graphs, calibrated reciprocity
  │   ├── diffusion_engine.py     IC + LT models, affinity seed selection
  │   ├── virality_scorer.py      Weighted 4-component virality score
  │   ├── demographic_engine.py   India-weighted / balanced age distributions
  │   ├── node2vec_module.py      Genuine Node2Vec embeddings + role analysis
  │   ├── extensions.py           Louvain, HITS, Girvan-Newman, link prediction, power-law, robustness
  │   ├── knowledge_graph.py      Concept relationship graph
  │   └── gemini_service.py       Gemini insights + numeric guard + rule-based fallback
  └── data/
      ├── content_catalog.json    Content types + age affinities
      ├── platform_profiles.json  Network topology profiles
      ├── scoring_config.json     Virality score weights + classification thresholds
      └── india_age_weights.json  Age cohort distribution weights
```

---

## Quick Start

### Prerequisites

- Python ≥ 3.11
- Node.js ≥ 20
- (Optional) A [Gemini API key](https://aistudio.google.com/) for AI-generated insights

### 1. Clone

```bash
git clone https://github.com/UJWAL0611/SNApr-.git
cd SNApr-
```

### 2. Backend

```bash
# Create a virtual environment
python3 -m venv backend/.venv
source backend/.venv/bin/activate        # Windows: backend\.venv\Scripts\activate

# Install dependencies
pip install -r backend/requirements.txt

# (Optional) Set environment variables
cp .env.example .env
# Edit .env to add your GEMINI_API_KEY (or leave blank for rule-based fallback)

# Run the server
cd backend
uvicorn main:app --reload --port 8000
```

API will be available at `http://localhost:8000`. Interactive docs: `http://localhost:8000/docs`

### 3. Frontend

```bash
cd frontend
cp .env.example .env     # or set VITE_API_URL=http://localhost:8000/api
npm install
npm run dev
```

Open `http://localhost:5173`

### 4. Using Make (recommended)

```bash
make setup          # install everything
make dev-backend    # start backend
make dev-frontend   # start frontend (new terminal)
make test-backend   # run all 25 tests
```

---

## Running Tests

```bash
# All 25 backend tests
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests -v

# Or via Make
make test-backend
```

Expected output: **25 passed, 0 failed**

---

## Key API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/network/profiles` | Available platform profiles |
| `GET` | `/api/simulations/content` | Content catalog |
| `POST` | `/api/network/generate` | Generate + cache a directed network |
| `POST` | `/api/simulations/run` | Run IC/LT simulation on a network |
| `GET` | `/api/simulations/runs/{run_id}/export` | Export run as JSON or CSV |
| `GET` | `/api/insights` | Textual insights (Gemini or rule-based) |
| `GET` | `/api/syllabus` | 17 SNA concepts with live metric values |

Full API documentation: [`docs/API.md`](docs/API.md)

---

## Virality Classification

| Class | Score Range | Meaning |
|-------|-------------|---------|
| **Low** | 0 – 24.9 | Content reached < 25% of theoretical spread |
| **Medium** | 25.0 – 49.9 | Moderate community penetration |
| **High** | 50.0 – 74.9 | High reach + multi-community spread |
| **Very High** | 75.0 – 100 | Near-maximum viral diffusion |

> These thresholds are project-defined for academic demonstration. They are not industry-standard metrics.

---

## Project Structure

```
SNApr-/
├── backend/
│   ├── engines/          Core SNA + diffusion engines
│   ├── routers/          FastAPI route handlers
│   ├── data/             JSON config + catalog files
│   ├── tests/            25 pytest tests
│   └── main.py           App entry point
├── frontend/
│   ├── src/
│   │   ├── components/   React panels + charts
│   │   ├── store/        Zustand state
│   │   ├── api/          API client
│   │   └── data/         Syllabus map
│   └── index.html
├── docs/
│   ├── PROJECT_REPORT.md Academic project report
│   └── API.md            Full API documentation
├── .github/workflows/    CI pipeline
├── Makefile              Developer shortcuts
├── docker-compose.yml    Docker setup
└── README.md             This file
```

---

## Limitations & Ethical Statement

- **Synthetic data only:** No real social media data is used or collected.
- **Model assumptions:** IC/LT models are academic abstractions; real virality depends on content quality, platform algorithms, timing, and human psychology.
- **No real user tracking:** All "users" are synthetic agents with probabilistic attributes.
- **Gemini is optional:** The app functions fully without an API key.
- **Scores are illustrative:** Virality scores are computed from a custom academic formula and should not be used for commercial decisions.

---

## License

Academic project — see [LICENSE](LICENSE) if present.
