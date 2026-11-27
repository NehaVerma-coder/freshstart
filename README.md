# FreshStart

**No fake offer gets in, no real one gets missed.**

FreshStart is an unattended offer-inbox agent for Indian freshers built with FastAPI, LangGraph, SQLite (WAL), and Next.js 16.

## Quickstart (Slice 0 Scaffold)

```bash
cp .env.example .env
make up
```

- API health: `http://localhost:8787/health`
- Web dashboard: `http://localhost:3000`

## Commands

```bash
make up      # Build and start api (:8787) and web (:3000) via Docker Compose
make test    # Run backend ruff + pytest --cov and frontend lint + tsc + vitest
make replay  # Run in offline replay mode (no API keys required)
make e2e     # Run Playwright + axe accessibility tests
```

## Safety & Architecture

- See [AGENT.md](AGENT.md), [SAFETY.md](SAFETY.md), [AGENTS.md](AGENTS.md), and [docs/traceability.md](docs/traceability.md).
- See [AI_DISCLOSURE.md](AI_DISCLOSURE.md) and [LICENSE](LICENSE) (MIT).
