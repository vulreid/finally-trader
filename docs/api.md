# API Notes

Base URL: `http://localhost:8200`

## Auth

- `POST /api/auth/signup`
- `POST /api/auth/login`

Both return a local bearer token.

## Workstation

- `GET /api/workstation`
- `GET /api/workstation/stream`
- `GET /api/quotes`
- `GET /api/settings`
- `PATCH /api/settings`

`/api/workstation/stream` is a Server-Sent Events endpoint that emits live workstation snapshots.

## Trading

- `POST /api/trades`
- `GET /api/trades`

Trades are simulated only.

## Assistant

- `POST /api/assistant`
- `POST /api/assistant/actions/{action_id}/confirm`
- `DELETE /api/assistant/actions/{action_id}`

Assistant action proposals are stored and require confirmation unless settings allow auto-execution. The assistant uses OpenRouter when configured and local structured fallback logic otherwise.

## Watchlist

- `POST /api/watchlist`

Adds or updates a ticker in the shared watchlist and refreshes available quotes.
