# FiNALLY Trader Workstation

Week 3 course-derived capstone: an AI-assisted simulated trading workstation.

FiNALLY, or Finance Ally, provides a local trading terminal with simple auth, SSE-driven live watchlist ticks, flash-on-price-change UI, $10k simulated cash, market-order instant fills, portfolio visualizations, persisted settings, and an assistant workflow that requires confirmation before executing trades unless the user explicitly enables auto-execution.

## Features

- Live price streaming over Server-Sent Events with green/red row flashes.
- Simulated portfolio with $10k starting cash, market orders, and instant fills.
- Portfolio heat map, P&L chart, positions, and recent trades.
- Assistant chat for portfolio summaries, rebalancing suggestions, trade proposals, and watchlist updates.
- Manual watchlist ticker entry plus assistant-driven watchlist additions.
- Optional Polygon/Massive market data and OpenRouter assistant integration through local environment variables.
- Dark terminal aesthetic inspired by data-dense finance workstations.

## Local Development

Backend:

```bash
cd backend
poetry install
poetry run uvicorn app.main:app --reload --port 8200
```

Frontend:

```bash
cd frontend
npm install
npm run dev -- --port 3200
```

Convenience scripts are in `scripts/`.

## Demo Account

- Email: `demo@example.com`
- Password: `password`

## Market Data

The backend can use Polygon/Massive when `POLYGON_API_KEY` or `MASSIVE_API_KEY` is present. `MARKET_DATA_PROVIDER=auto` tries Polygon/Massive first, then Stooq, then deterministic simulation. Explicit provider values are `polygon`, `massive`, `stooq`, and `simulated`.

The SSE stream uses lightweight quote ticks for live UI movement without persisting every tick to SQLite.

## Assistant

Set `OPENROUTER_API_KEY` and optionally `OPENROUTER_MODEL` to enable the real LLM-backed assistant. Without those values, the app uses a local structured fallback that supports summaries, explicit buy/sell actions, watchlist additions, and simple rebalancing suggestions.

## Tests

Backend:

```bash
cd backend
poetry run pytest
```

Frontend build and E2E:

```bash
cd frontend
npm run build
npm run test:e2e
```

## Disclaimer

This is an educational simulated trading app. It is not financial advice and does not place real trades.
