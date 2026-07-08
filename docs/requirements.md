# Requirements

## Product

Build a polished local-first AI trading workstation inspired by Week 3 of the course. The app is named `FiNALLY`, short for `Finance Ally`.

## User Decisions

- Separate fresh repository.
- Simple email/password auth.
- Persist settings.
- Assistant trade actions require confirmation by default.
- A settings toggle may allow assistant trade auto-execution.
- Prefer public real market data where feasible; fall back to deterministic simulation.
- Use Polygon/Massive market data when a key is configured.
- Use OpenRouter for the assistant when a key/model are configured.
- Seed a sensible large-cap US watchlist.

## MVP Scope

- Sign in/sign up.
- Seed demo user.
- Watchlist with large-cap symbols.
- Watchlist management by manual ticker entry and assistant action.
- Quote endpoint with source indicator.
- Live price stream via Server-Sent Events.
- Green/red flash animation when streamed prices move.
- Portfolio account with cash balance.
- Default simulated cash balance of $10,000.
- Holdings, market values, allocation weights, unrealized P&L.
- Buy and sell simulated trades.
- Market-order instant fills.
- Trade history.
- Portfolio heat map.
- Portfolio P&L chart.
- Price sparkline-style history.
- Assistant chat:
  - summarizes portfolio;
  - answers simple allocation questions;
  - gives simple rebalancing/advice proposals;
  - proposes buy/sell actions from user text;
  - proposes watchlist additions from user text;
  - uses OpenRouter structured output when configured;
  - falls back to deterministic local structured actions when not configured;
  - applies actions only after confirmation unless auto-execution is enabled.
- Settings:
  - assistant auto-trade toggle;
  - starting cash persisted on account creation;
  - preferred data provider.
- Docker support and local dev scripts.
- Playwright E2E coverage for live dashboard, SSE ticks, watchlist updates, trades, and assistant summary.

## Non-Goals

- Real brokerage integration.
- Custom roles, 2FA, or enterprise auth.
- Real financial advice.
- Complex multi-container deployment for MVP.
