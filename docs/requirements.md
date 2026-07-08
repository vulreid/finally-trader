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
- Seed a sensible large-cap US watchlist.

## MVP Scope

- Sign in/sign up.
- Seed demo user.
- Watchlist with large-cap symbols.
- Quote endpoint with source indicator.
- Portfolio account with cash balance.
- Holdings, market values, allocation weights, unrealized P&L.
- Buy and sell simulated trades.
- Trade history.
- Portfolio heat map.
- Price sparkline-style history.
- Assistant chat:
  - summarizes portfolio;
  - answers simple allocation questions;
  - proposes buy/sell actions from user text;
  - applies actions only after confirmation unless auto-execution is enabled.
- Settings:
  - assistant auto-trade toggle;
  - starting cash persisted on account creation;
  - preferred data provider.
- Docker support and local dev scripts.

## Non-Goals

- Real brokerage integration.
- Custom roles, 2FA, or enterprise auth.
- Real financial advice.
- Complex multi-container deployment for MVP.
