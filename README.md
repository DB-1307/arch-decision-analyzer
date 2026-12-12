# Mini Architecture Decision Analyzer

A small web app that helps developers compare software architecture options
(Monolithic, Microservices, Layered, …) against weighted quality attributes,
explains which option fits best and why, and records the outcome as an
[Architecture Decision Record](https://adr.github.io/) (ADR).

![Analyzer dashboard](docs/screenshot.png)

## Features

- **Select architecture options**: Monolithic, Microservices, Layered (N-tier),
  Modular Monolith, Event-Driven and Serverless.
- **Define evaluation criteria**: Performance, Scalability, Maintainability and
  Complexity, plus optional Fault Tolerance and Time to Market. Weight each one
  0–10, or start from a preset (*Small team / MVP*, *Spiky traffic*, *High scale*, …).
- **Compare architectures**: a comparison matrix with a rating, label and
  rationale in every cell, charts, and the advantages and disadvantages of each option.
  Click any rating to adjust it for this decision, with a reason.
- **Decision summary**: the recommended option, its margin, the criteria that decided it,
  the trade-offs you accept, and a **sensitivity check** (would the winner change
  if one weight were removed, halved or doubled?).
- **Document the decision**: record the chosen option and notes, and export a
  Markdown ADR.

## How the recommendation works

The analyzer uses a **weighted decision matrix**
([`backend/app/scoring.py`](backend/app/scoring.py)):

1. Each architecture has a rating of 1–5 per criterion
   ([`seed_data.py`](backend/app/seed_data.py)), each with a short rationale.
2. "Lower is better" criteria (Complexity) are inverted (`6 − rating`) so that
   higher is better everywhere.
3. Weights are normalised to sum to 1, so the weighted score stays on the 1–5 scale:
   `score = Σ weightᵢ × effective_ratingᵢ`.
4. The explanation compares the winner and the runner-up criterion by criterion.
   The biggest weighted advantages become "why", and the disadvantages become
   "trade-offs".
5. Sensitivity: each weight is set to ×0, ×0.5, ×1.5 and ×2 in turn, and the
   check reports any change of winner.

The ratings are opinionated defaults, not facts. That is why every analysis can
override them, and the ADR records the adjustments.

## Tech stack

| Layer | Tech |
|---|---|
| Frontend | React 19 + TypeScript, Vite, React Router, Recharts |
| Backend | Python 3.11+, FastAPI, SQLAlchemy 2, Pydantic 2 |
| Database | SQLite |
| Tests | pytest (scoring engine and API) |

## Getting started

Requirements: **Python 3.11+** and **Node.js 20+**.

```bash
git clone https://github.com/DB-1307/arch-decision-analyzer.git
cd arch-decision-analyzer
```

When it is running:

- App: http://localhost:5173
- API and interactive docs: http://localhost:8000/docs

The SQLite database (`backend/analyzer.db`) is created and seeded on first start,
and keeps your saved analyses between runs. Set `DATABASE_URL` to use another location.

### Windows (PowerShell)

**First time only (setup):**

```powershell
# Backend
cd backend
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
cd ..

# Frontend
cd frontend
npm install
cd ..
```

**Every time you want to run it** (two terminals, backend first):

```powershell
# Terminal 1
cd backend
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

```powershell
# Terminal 2
cd frontend
npm run dev
```

Open http://localhost:5173. Stop it with **Ctrl + C** in both terminals.

### macOS / Linux

One command does the setup (first run only) and starts both servers:

```bash
./dev.sh
```

Or run each part yourself:

```bash
# First time only
cd backend && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && cd ..
cd frontend && npm install && cd ..

# Every time (two terminals)
cd backend && .venv/bin/uvicorn app.main:app --reload --port 8000
cd frontend && npm run dev
```

### When do I need to run setup again?

Only when you clone into a new folder, or when `backend/requirements.txt` or
`frontend/package.json` changes. `.venv` and `node_modules` are not stored in Git;
they are rebuilt from those files.

### Troubleshooting

| Problem | Fix |
|---|---|
| `python3` not found on Windows | Use `py` (the Python launcher) instead |
| Page says "Could not reach the API" | The backend isn't running. Start Terminal 1 first |
| `'vite' is not recognized` | Run `npm install` in `frontend` |
| Port 8000 or 5173 already in use | An earlier run is still open. Press Ctrl + C in its terminal |

### Tests

```powershell
cd backend
.venv\Scripts\python -m pytest     # Windows
.venv/bin/python -m pytest           # macOS / Linux
```

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/architectures` | Library of architectures with ratings, pros and cons |
| GET | `/api/criteria` | Evaluation criteria |
| GET | `/api/presets` | Weight presets |
| POST | `/api/evaluate` | Score options without saving (live preview) |
| GET / POST | `/api/analyses` | List or create saved analyses |
| GET / PUT / DELETE | `/api/analyses/{id}` | Read, replace or delete an analysis |
| PUT | `/api/analyses/{id}/decision` | Record the chosen architecture and notes |
| GET | `/api/analyses/{id}/result` | Evaluation of a saved analysis |
| GET | `/api/analyses/{id}/adr` | Markdown ADR download |

## Project structure

```
backend/
  app/
    main.py        FastAPI app and routes
    scoring.py     pure weighted-matrix engine (no DB)
    services.py    DB <-> scoring glue, validation
    adr.py         Markdown ADR renderer
    models.py      SQLAlchemy models
    schemas.py     Pydantic request/response models
    seed_data.py   architectures, criteria, ratings, presets
  tests/
frontend/
  src/
    pages/         Analyses list, editor dashboard, library
    components/    charts, comparison matrix, summary, decision panel
    api.ts         typed API client
```

## Data model

```
architectures(key, name, summary, pros, cons, best_for)
criteria(key, name, description, higher_is_better, default_weight)
ratings(architecture_key, criterion_key, score, rationale)
analyses(id, title, context, chosen_architecture, decision_notes, created_at, updated_at)
analysis_options(analysis_id, architecture_key, position)
analysis_weights(analysis_id, criterion_key, weight)
rating_overrides(analysis_id, architecture_key, criterion_key, score, rationale)
```

## Ideas for next steps

- Custom architectures and criteria created from the UI
- Side-by-side comparison of two saved analyses
- Exporting the report as a PDF
- Docker Compose for one-command deployment
