# ViralScope Backend

FastAPI backend for **ViralScope** — a social network analysis app that simulates content virality on synthetic Indian social networks using SNA algorithms and AI-powered insights.

---

## Prerequisites

- Python 3.11+
- pip

---

## Setup

### 1. Clone / navigate to the backend directory

```bash
cd backend
```

### 2. Create and activate a virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key (optional — a rich rule-based fallback is used if not set):

```
GEMINI_API_KEY=your_gemini_api_key_here
```

### 5. Run the development server

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`.

Interactive API docs: `http://localhost:8000/docs`

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/catalog` | Full content catalog (7 categories, 4 scenarios each) |
| GET | `/api/catalog/{category_id}` | Single category |
| GET | `/api/catalog/{category_id}/{scenario_id}` | Single scenario |
| GET | `/api/profiles` | All simulation profiles |
| GET | `/api/profiles/{profile_id}` | Single profile |
| POST | `/api/network/generate` | Generate synthetic network |
| POST | `/api/simulations/run` | Run full simulation pipeline |
| POST | `/api/insights` | Generate AI/rule-based insights |
| GET | `/api/insights/status` | Gemini availability status |

---

## Simulation Pipeline

```
Content + Profile
      │
      ▼
DemographicEngine  →  age-group distribution
      │
      ▼
NetworkGenerator   →  graph (BA / WS / SBM)
      │
      ▼
NetworkAnalyzer    →  metrics, PageRank, communities
      │
      ▼
DiffusionEngine    →  IC or LT model (n runs)
      │
      ▼
ViralityScorer     →  Virality Index (0–100)
      │
      ▼
Node2VecModule     →  2D embeddings for visualisation
      │
      ▼
GeminiService      →  AI narrative insights
```

---

## Simulation Profiles

| ID | Label | Graph Model |
|----|-------|-------------|
| `platform_neutral` | Platform-Neutral | Barabási–Albert (m=3) |
| `follower_centric` | Follower-Centric | Barabási–Albert (m=4) |
| `recommendation_centric` | Recommendation-Centric | Stochastic Block Model (8 communities) |
| `repost_centric` | Repost-Centric | Watts–Strogatz |
| `community_centric` | Community-Centric | Stochastic Block Model (12 communities) |

---

## Content Categories

Entertainment · Music & Dance · Education · News & Information · Sports & Gaming · Technology · Lifestyle

---

## Notes

- **node2vec** embeddings fall back to deterministic mock embeddings if the library has issues.
- **Gemini** insights fall back to rich rule-based text referencing actual simulation numbers.
- Large networks (>1 000 nodes) use approximate diameter/path-length via random sampling.
- Edge lists in API responses are capped at 5 000 for payload size management.
