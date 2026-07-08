# FiNALLY Trader Workstation

Week 3 course-derived capstone: an AI-assisted simulated trading workstation.

FiNALLY, or Finance Ally, provides a local trading terminal with simple auth, watchlist prices, simulated portfolio trading, a portfolio heat map, persisted settings, and an assistant workflow that requires confirmation before executing trades unless the user explicitly enables auto-execution.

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

The backend tries a public quote provider when configured with `MARKET_DATA_PROVIDER=auto` or `stooq`. If public data is unavailable, it falls back to deterministic simulated prices so the workstation remains usable offline.

## Disclaimer

This is an educational simulated trading app. It is not financial advice and does not place real trades.
