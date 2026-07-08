# FiNALLY Agent Rules

- Build in small verified loops.
- Keep architecture simple; prefer one backend, one frontend, one SQLite database, and one Docker workflow.
- Use a market-data provider boundary. Public real data is best effort; deterministic simulator must always work.
- Assistant trade actions require explicit user confirmation unless persisted settings allow auto-execution.
- Do not add real brokerage integration.
- Do not commit secrets, runtime databases, virtualenvs, or build outputs.
- Preserve a financial disclaimer in the product.
- Prefer focused tests for trade math, persistence, auth, settings, assistant action validation, and API behavior.
- Use multi-agent review only after the core app exists and can be tested.
