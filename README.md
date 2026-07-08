# FiNALLY Trader Workstation

FiNALLY, short for Finance Ally, is a Week 3 course-derived capstone project: a local AI-assisted simulated trading workstation with live market-style updates, a virtual portfolio, assistant-driven trade proposals, and a dense Bloomberg-inspired interface.

The app is intentionally educational. It does not place real trades and should not be treated as financial advice.

## Highlights

- Live quote updates over Server-Sent Events with green/red flash animations.
- Simulated portfolio with `$10,000` starting cash, market orders, instant fills, positions, cash, holdings, and P&L.
- Portfolio visualizations including a heat map, P&L chart, selected-symbol sparkline, and recent trade ledger.
- AI assistant sidebar for portfolio summaries, trade ideas, rebalancing suggestions, and watchlist additions.
- Assistant trade proposals require confirmation by default; users can enable auto-execution in settings.
- Watchlist management through manual ticker entry or assistant actions.
- Optional Massive/Polygon market data, Stooq fallback, and deterministic simulator fallback.
- Optional OpenRouter-backed assistant with deterministic local fallback when no LLM key is configured.
- Simple local auth with a seeded demo account.
- SQLite persistence for users, settings, watchlists, trades, pending assistant actions, and portfolio state.

## Tech Stack

- Frontend: Next.js, React, TypeScript, CSS modules-style global stylesheet, lucide-react icons.
- Backend: FastAPI, Pydantic, SQLite, Poetry.
- Streaming: FastAPI `StreamingResponse` with SSE events.
- Testing: Pytest for backend API coverage, Playwright for browser E2E coverage.
- Packaging: Dockerfiles plus Docker Compose for local container workflow.

## Project Structure

```text
.
├── backend/          # FastAPI app, SQLite repository, market data, assistant logic
├── frontend/         # Next.js trading workstation UI and Playwright E2E tests
├── docs/             # Course-derived requirements, API notes, schema notes, implementation plan
├── scripts/          # Local start/test helpers
├── docker-compose.yml
└── agents.md         # Course workflow notes for AI-assisted development
```

## Demo Login

```text
Email: demo@example.com
Password: password
```

You can also create local users from the sign-up screen.

## Local Setup

Install backend dependencies:

```bash
cd backend
poetry install
```

Install frontend dependencies:

```bash
cd frontend
npm install
```

Start the backend:

```bash
./scripts/start-backend.sh
```

Start the frontend:

```bash
./scripts/start-frontend.sh
```

Open:

```text
http://localhost:3200
```

The backend listens on:

```text
http://localhost:8200
```

## Environment Variables

Copy `.env.example` or create `backend/.env` for local-only secrets:

```bash
cp .env.example backend/.env
```

Supported backend variables:

```text
DATABASE_PATH=data/finally.sqlite3
MARKET_DATA_PROVIDER=auto
POLYGON_API_KEY=
MASSIVE_API_KEY=
ASSISTANT_PROVIDER=auto
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openai/gpt-4o-mini
```

`MARKET_DATA_PROVIDER=auto` tries Massive/Polygon first when a key exists, then Stooq, then deterministic simulation. Explicit provider values are `polygon`, `massive`, `stooq`, and `simulated`.

Secrets in `backend/.env` are ignored by git.

## Market Data

The course demo referenced real live data through Massive/Polygon. This implementation supports that workflow through `MASSIVE_API_KEY` or `POLYGON_API_KEY`.

If no paid/provider key is available, the app remains usable:

1. `auto` tries provider data first.
2. It falls back to public Stooq quotes where available.
3. It finally falls back to deterministic simulated ticks so the UI, SSE stream, flash animations, trades, and tests continue to work offline.

Provider calls are cached and throttled because free/default Massive or Polygon keys can be rate-limited quickly by a streaming watchlist. If the provider returns `429`, the UI shows a provider fallback source such as `massive-fallback` while the backend waits before trying the provider again.

## Assistant Behavior

The assistant endpoint returns natural-language replies plus structured actions. The backend validates actions before storing or executing them.

Supported actions include:

- summarize portfolio and allocation
- propose buys or sells
- suggest simple rebalancing actions
- add symbols to the watchlist
- auto-execute assistant trades only when the user enables the setting

With `OPENROUTER_API_KEY`, the backend can use an OpenRouter model. Without it, the deterministic local assistant keeps the app functional for demos and tests.

## Tests

Backend API tests:

```bash
cd backend
poetry run pytest
```

Frontend build:

```bash
cd frontend
npm run build
```

Playwright E2E:

```bash
cd frontend
npm run test:e2e
```

The E2E suite expects the backend and frontend to be running locally.

## Docker

Build and run:

```bash
docker compose up --build
```

Stop:

```bash
docker compose down
```

Docker Compose passes optional provider and assistant environment variables through to the backend.

## Safety Notes

- This app is simulation-only.
- It does not connect to a brokerage.
- Market orders are instant virtual fills against the current quote.
- Assistant output is advisory inside the demo and is validated by backend rules before any simulated action is recorded.
- Do not commit API keys or local SQLite data.
