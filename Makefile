.PHONY: up down test e2e run-fixture check-fixture-verdicts trap replay rearm

up:
	docker compose up -d --build
	./scripts/wait_health.sh

down:
	docker compose down

test:
	cd backend && uv run ruff check . && uv run ruff format --check . && uv run pytest -q --cov=app --cov-report=term-missing --cov-fail-under=75
	cd frontend && npm run lint && npm run typecheck && npm test

e2e:
	cd frontend && npm run test:e2e

replay:
	MODE=replay MAILBOX=fixture LLM_MOCK=1 docker compose up -d --build
	./scripts/wait_health.sh

run-fixture:
	@echo "NOT CONFIGURED: fixture runner is implemented in S1/S2"

check-fixture-verdicts:
	@echo "NOT CONFIGURED: fixture verdict check is implemented in S2"

trap:
	@echo "NOT CONFIGURED: Trap Pack runner (scripts/trap.py) is implemented in S2/Hardening"

rearm:
	@echo "NOT CONFIGURED: kill-switch CLI rearm is implemented in S3"
