# FiNALLY Trader Workstation

Week 3 course-derived capstone: an AI-assisted simulated trading workstation.

FiNALLY, or Finance Ally, provides a local trading terminal with simple auth, SSE-driven live watchlist ticks, flash-on-price-change UI, $10k simulated cash, market-order instant fills, portfolio visualizations, persisted settings, and an assistant workflow that requires confirmation before executing trades unless the user explicitly enables auto-execution.

## Features

- Live price streaming over Server-Sent Events with green/red row flashes.
- Simulated portfolio with $10k starting cash, market orders, and instant fills.
- Portfolio heat map, P&L chart, positions, and recent trades.
- Assistant chat for portfolio summaries, trade proposals, and watchlist updates.
- Manual watchlist ticker entry plus assistant-driven watchlist additions.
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

The backend tries a public quote provider when configured with `MARKET_DATA_PROVIDER=auto` or `stooq`. If public data is unavailable, it falls back to deterministic simulated prices so the workstation remains usable offline. The SSE stream uses lightweight quote ticks for live UI movement without persisting every tick to SQLite.

## Disclaimer

This is an educational simulated trading app. It is not financial advice and does not place real trades.
