# Operator application — development and verification targets.
#
# The repository's own checks (`doctor`, `pytest tests/`) are the baseline and
# run first in `verify`. If they are red, nothing else matters.

SHELL := /bin/sh
PYTHON ?= python
API_DIR := services/application_api
WEB_FILTER := --filter @wholesale-os/web

.DEFAULT_GOAL := help

.PHONY: help
help: ## Show this help
	@grep -hE '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-24s\033[0m %s\n", $$1, $$2}'

# --- Baseline: the repository's own checks ---------------------------------

.PHONY: doctor
doctor: ## Verify workspace configuration consistency
	$(PYTHON) -m engine.cli doctor

.PHONY: engine-test
engine-test: ## Run the existing deterministic test suite
	$(PYTHON) -m pytest tests/ -q

# --- Application API --------------------------------------------------------

.PHONY: api-install
api-install: ## Install API dependencies
	$(PYTHON) -m pip install -e "$(API_DIR)[dev]"

.PHONY: api-dev
api-dev: ## Run the application API on :8000
	cd $(API_DIR) && APP_ENV=development APP_RUNTIME_MODE=$${APP_RUNTIME_MODE:-DEMO} \
		$(PYTHON) -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

.PHONY: api-test
api-test: ## Run the application API test suite
	cd $(API_DIR) && $(PYTHON) -m pytest tests/ -q

.PHONY: api-lint
api-lint: ## Lint the application API
	cd $(API_DIR) && $(PYTHON) -m ruff check app tests

.PHONY: api-typecheck
api-typecheck: ## Type-check the application API
	cd $(API_DIR) && $(PYTHON) -m mypy app --ignore-missing-imports

# --- Web --------------------------------------------------------------------

.PHONY: web-install
web-install: ## Install workspace dependencies
	pnpm install --frozen-lockfile

.PHONY: dev
dev: ## Run the web app on :3000 (API must be running)
	pnpm $(WEB_FILTER) dev

.PHONY: web-build
web-build: ## Production build
	pnpm $(WEB_FILTER) build

.PHONY: web-test
web-test: ## Component and static-guard tests
	pnpm $(WEB_FILTER) test

.PHONY: web-lint
web-lint: ## Lint the web app
	pnpm $(WEB_FILTER) lint

.PHONY: web-typecheck
web-typecheck: ## Type-check the web app
	pnpm $(WEB_FILTER) typecheck

.PHONY: e2e
e2e: ## End-to-end and accessibility suite (API and web must be running)
	pnpm $(WEB_FILTER) test:e2e

# --- Generated artifacts ----------------------------------------------------

.PHONY: generate-api-client
generate-api-client: ## Regenerate the typed client from OpenAPI
	node scripts/generate-api-client.mjs

.PHONY: check-client-drift
check-client-drift: generate-api-client ## Fail when the committed client is stale
	@git diff --exit-code packages/api-client/src/generated \
		|| (echo "\nThe generated API client is out of date. Run 'make generate-api-client' and commit the result." && exit 1)

# --- Local stack ------------------------------------------------------------

.PHONY: local-up
local-up: ## Start PostgreSQL and object storage
	docker compose up -d db objectstore

.PHONY: local-bootstrap
local-bootstrap: local-up ## Apply the canonical schema unchanged
	$(PYTHON) scripts/bootstrap_local.py

.PHONY: local-reset
local-reset: ## Destroy local volumes and start clean
	docker compose down -v
	$(MAKE) local-bootstrap

.PHONY: local-down
local-down: ## Stop the local stack
	docker compose down

# --- Guards -----------------------------------------------------------------

.PHONY: check-boundaries
check-boundaries: ## Fail when a protected path changed
	$(PYTHON) scripts/check_protected_boundaries.py --base $${BASE_REF:-origin/main}

.PHONY: secret-scan
secret-scan: ## Fail when a credential shape appears in tracked files
	$(PYTHON) scripts/secret_scan.py

.PHONY: bundle-budget
bundle-budget: ## Fail when a route exceeds its JavaScript budget
	$(PYTHON) scripts/bundle_budget.py

# --- Aggregates -------------------------------------------------------------

.PHONY: verify
verify: doctor engine-test api-lint api-test web-typecheck web-test web-build check-boundaries secret-scan ## Everything except e2e

.PHONY: verify-all
verify-all: verify e2e ## Everything, including e2e

.PHONY: clean
clean: ## Remove build output
	rm -rf apps/web/.next apps/web/test-results apps/web/playwright-report
	find . -name "__pycache__" -type d -prune -exec rm -rf {} +
