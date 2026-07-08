# API Notes

Base URL: `http://localhost:8200`

## Auth

- `POST /api/auth/signup`
- `POST /api/auth/login`

Both return a local bearer token.

## Workstation

- `GET /api/workstation`
- `GET /api/quotes`
- `GET /api/settings`
- `PATCH /api/settings`

## Trading

- `POST /api/trades`
- `GET /api/trades`

Trades are simulated only.

## Assistant

- `POST /api/assistant`
- `POST /api/assistant/actions/{action_id}/confirm`
- `DELETE /api/assistant/actions/{action_id}`

Assistant action proposals are stored and require confirmation unless settings allow auto-execution.
