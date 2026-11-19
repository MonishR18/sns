.PHONY: dev-backend dev-frontend test-backend build-frontend lint-frontend setup help

## ── ViralScope Makefile ────────────────────────────────────────────────────────
## Usage: make <target>

VENV        = backend/.venv
PYTHON      = $(VENV)/bin/python
PYTEST      = PYTHONPATH=backend $(VENV)/bin/pytest
UVICORN     = PYTHONPATH=backend $(VENV)/bin/uvicorn

help:          ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*##' Makefile | awk 'BEGIN{FS=":.*##"} {printf "  \033[36m%-20s\033[0m %s\n",$$1,$$2}'

## ── Setup ─────────────────────────────────────────────────────────────────────

setup:         ## Install all dependencies (backend + frontend)
	@echo "▶ Creating Python venv..."
	python3 -m venv $(VENV)
	$(VENV)/bin/pip install --upgrade pip
	$(VENV)/bin/pip install -r backend/requirements.txt
	@echo "▶ Installing frontend packages..."
	cd frontend && npm ci
	@echo "✅ Setup complete."

## ── Development ───────────────────────────────────────────────────────────────

dev-backend:   ## Start FastAPI backend with hot-reload on port 8000
	$(UVICORN) main:app --reload --port 8000 --app-dir backend

dev-frontend:  ## Start Vite dev server on port 5173
	cd frontend && npm run dev

## ── Testing ───────────────────────────────────────────────────────────────────

test-backend:  ## Run all 25 backend pytest tests
	$(PYTEST) backend/tests -v

test-backend-fast: ## Run tests without verbose output
	$(PYTEST) backend/tests -q

## ── Frontend ──────────────────────────────────────────────────────────────────

lint-frontend: ## Run ESLint on the frontend
	cd frontend && npm run lint

build-frontend: ## Production build of the frontend
	cd frontend && npm run build

## ── Misc ──────────────────────────────────────────────────────────────────────

clean:         ## Remove build artifacts
	rm -rf frontend/dist backend/__pycache__ backend/**/__pycache__
