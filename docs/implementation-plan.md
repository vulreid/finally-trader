# Implementation Plan

1. Create repo, docs, ignores, and scripts.
2. Build FastAPI backend with SQLite, seed data, auth, settings, watchlist, quotes, portfolio, trades, and assistant action validation.
3. Build Next.js frontend as a workstation, not a landing page.
4. Connect auth, dashboard, trades, settings, and assistant confirmation flow.
5. Add backend tests for auth, seed data, quotes fallback, trades, settings, assistant proposals, and confirmation behavior.
6. Add Dockerfile and compose workflow.
7. Run tests/build, verify in browser, and commit meaningful checkpoints.

## Architecture

- `backend`: FastAPI and SQLite managed by Poetry.
- `frontend`: Next.js and TypeScript.
- `scripts`: local start/test helpers.
- `docs`: requirements, API, schema, checkpoints.

## Data Source Strategy

Use a provider abstraction:

- `auto`: try public data, fall back to simulator.
- `stooq`: public CSV quote attempt.
- `simulated`: deterministic local quote generation.

The simulator is the reliability baseline and is suitable for tests and offline use.
