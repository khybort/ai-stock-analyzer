.PHONY: help install setup up down restart build logs ps clean clean-docker clean-volumes
.PHONY: db-migrate db-upgrade db-downgrade db-reset db-shell
.PHONY: dev dev-backend dev-frontend
.PHONY: test test-backend test-frontend test-coverage
.PHONY: lint format type-check
.PHONY: shell-backend shell-db health status caddy-trust caddy-untrust
.PHONY: llm-summary llm-cost llm-by-operation llm-watch llm-tokens-local _llm-token

# Load .env so health checks / URLs match the active Caddy ports.
-include .env
export

# Variables
DOCKER_COMPOSE = docker-compose
DOCKER_COMPOSE_FILE = docker-compose.yml
BACKEND_DIR = backend
FRONTEND_DIR = frontend
PUBLIC_URL ?= https://localhost

# Colors for output
GREEN  := $(shell tput -Txterm setaf 2)
YELLOW := $(shell tput -Txterm setaf 3)
RED    := $(shell tput -Txterm setaf 1)
RESET  := $(shell tput -Txterm sgr0)

# Default target
.DEFAULT_GOAL := help

##@ Help

help: ## Show this help message
	@echo "$(GREEN)AI Stock Analyzer - Makefile Commands$(RESET)"
	@echo ""
	@echo "$(YELLOW)Usage:$(RESET)"
	@echo "  make [target]"
	@echo ""
	@echo "$(YELLOW)Available targets:$(RESET)"
	@awk 'BEGIN {FS = ":.*##"; printf "\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  $(GREEN)%-20s$(RESET) %s\n", $$1, $$2 } /^##@/ { printf "\n$(YELLOW)%s$(RESET)\n", substr($$0, 5) } ' $(MAKEFILE_LIST)

##@ Setup & Installation

install: ## Install all dependencies (backend + frontend)
	@echo "$(GREEN)Installing dependencies...$(RESET)"
	@cd $(BACKEND_DIR) && pip install -r requirements.txt
	@cd $(FRONTEND_DIR) && npm install
	@echo "$(GREEN)✓ Dependencies installed$(RESET)"

setup: install db-migrate ## Initial setup (install + migrate database)
	@echo "$(GREEN)✓ Setup complete!$(RESET)"
	@echo "$(YELLOW)Run 'make up' to start all services$(RESET)"

##@ Docker Operations

up: ## Start all services
	@echo "$(GREEN)Starting all services...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up -d
	@echo "$(GREEN)✓ Services started$(RESET)"
	@echo "$(YELLOW)Waiting for services to be healthy...$(RESET)"
	@echo "$(YELLOW)Waiting 15 seconds for backend to fully start...$(RESET)"
	@sleep 15
	@echo "$(YELLOW)Checking backend health (retrying up to 3 times)...$(RESET)"
	@for i in 1 2 3; do \
		if curl -sk $(PUBLIC_URL)/health > /dev/null 2>&1; then \
			echo "$(GREEN)✓ Backend is ready$(RESET)"; \
			break; \
		else \
			echo "$(YELLOW)  Attempt $$i/3: Backend not ready yet, waiting 5 more seconds...$(RESET)"; \
			sleep 5; \
		fi; \
	done
	@make health

up-build: ## Build and start all services (dev mode — hot reload)
	@echo "$(GREEN)Building and starting all services...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up -d --build
	@echo "$(GREEN)✓ Services built and started$(RESET)"
	@make health

up-prod: ## Start all services in production mode (no override, no hot reload)
	@echo "$(GREEN)Starting in production mode...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up -d
	@make health

up-build-prod: ## Build and start in production mode
	@echo "$(GREEN)Building and starting in production mode...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up -d --build
	@make health

down: ## Stop all services
	@echo "$(YELLOW)Stopping all services...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) down
	@echo "$(GREEN)✓ Services stopped$(RESET)"

restart: ## Restart all services
	@echo "$(YELLOW)Restarting all services...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) restart
	@echo "$(GREEN)✓ Services restarted$(RESET)"

build: ## Build all Docker images
	@echo "$(GREEN)Building Docker images...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) build
	@echo "$(GREEN)✓ Images built$(RESET)"

logs: ## Show logs from all services
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) logs -f

logs-backend: ## Show backend logs
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) logs -f backend

logs-frontend: ## Show frontend logs
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) logs -f frontend

logs-worker: ## Show Celery worker logs
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) logs -f celery-worker

logs-beat: ## Show Celery beat logs
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) logs -f celery-beat

ps: ## Show running services
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) ps

status: ps health ## Show status of all services

##@ Database Operations

db-migrate: ## Run database migrations
	@echo "$(GREEN)Running database migrations...$(RESET)"
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec -T backend alembic upgrade head || \
		$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) run --rm backend alembic upgrade head
	@echo "$(GREEN)✓ Migrations completed$(RESET)"

db-upgrade: db-migrate ## Alias for db-migrate

db-downgrade: ## Rollback last migration
	@echo "$(YELLOW)Rolling back last migration...$(RESET)"
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec -T backend alembic downgrade -1 || \
		$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) run --rm backend alembic downgrade -1
	@echo "$(GREEN)✓ Migration rolled back$(RESET)"

db-reset: ## Reset database (WARNING: Deletes all data)
	@echo "$(RED)WARNING: This will delete all data!$(RESET)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) down -v postgres; \
		$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up -d postgres; \
		sleep 5; \
		make db-migrate; \
		echo "$(GREEN)✓ Database reset$(RESET)"; \
	fi

db-shell: ## Open PostgreSQL shell
	@echo "$(GREEN)Opening PostgreSQL shell...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec postgres psql -U user -d stock_analyzer

db-create-migration: ## Create a new migration (usage: make db-create-migration NAME=migration_name)
	@if [ -z "$(NAME)" ]; then \
		echo "$(RED)Error: NAME is required$(RESET)"; \
		echo "Usage: make db-create-migration NAME=migration_name"; \
		exit 1; \
	fi
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec -T backend alembic revision --autogenerate -m "$(NAME)" || \
		$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) run --rm backend alembic revision --autogenerate -m "$(NAME)"
	@echo "$(GREEN)✓ Migration created$(RESET)"

##@ Development

dev: ## Start all services in development mode
	@echo "$(GREEN)Starting development environment...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) up

dev-backend: ## Start only backend in development mode (without Docker)
	@echo "$(GREEN)Starting backend in development mode...$(RESET)"
	@cd $(BACKEND_DIR) && uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

dev-frontend: ## Start only frontend in development mode (without Docker)
	@echo "$(GREEN)Starting frontend in development mode...$(RESET)"
	@cd $(FRONTEND_DIR) && npm run dev

dev-celery-worker: ## Start Celery worker in development mode (without Docker)
	@echo "$(GREEN)Starting Celery worker...$(RESET)"
	@cd $(BACKEND_DIR) && celery -A src.infrastructure.scheduler.celery_app worker --loglevel=info

dev-celery-beat: ## Start Celery beat in development mode (without Docker)
	@echo "$(GREEN)Starting Celery beat...$(RESET)"
	@cd $(BACKEND_DIR) && celery -A src.infrastructure.scheduler.celery_app beat --loglevel=info

##@ Testing

test: test-backend test-frontend ## Run all tests

test-backend: ## Run backend tests
	@echo "$(GREEN)Running backend tests...$(RESET)"
	@cd $(BACKEND_DIR) && pytest tests/ -v
	@echo "$(GREEN)✓ Backend tests completed$(RESET)"

test-frontend: ## Run frontend tests
	@echo "$(GREEN)Running frontend tests...$(RESET)"
	@cd $(FRONTEND_DIR) && npm test
	@echo "$(GREEN)✓ Frontend tests completed$(RESET)"

test-coverage: ## Run tests with coverage report
	@echo "$(GREEN)Running tests with coverage...$(RESET)"
	@cd $(BACKEND_DIR) && pytest tests/ --cov=src --cov-report=html --cov-report=term
	@echo "$(GREEN)✓ Coverage report generated$(RESET)"
	@echo "$(YELLOW)Open htmlcov/index.html to view coverage report$(RESET)"

test-unit: ## Run only unit tests
	@echo "$(GREEN)Running unit tests...$(RESET)"
	@cd $(BACKEND_DIR) && pytest tests/unit/ -v

test-integration: ## Run only integration tests
	@echo "$(GREEN)Running integration tests...$(RESET)"
	@cd $(BACKEND_DIR) && pytest tests/integration/ -v

test-e2e: ## Run only E2E tests
	@echo "$(GREEN)Running E2E tests...$(RESET)"
	@cd $(BACKEND_DIR) && pytest tests/e2e/ -v

##@ Code Quality

lint: lint-backend lint-frontend ## Run all linters

lint-backend: ## Lint backend code
	@echo "$(GREEN)Linting backend code...$(RESET)"
	@cd $(BACKEND_DIR) && flake8 src/ tests/ --max-line-length=120 --exclude=venv,__pycache__
	@echo "$(GREEN)✓ Backend linting completed$(RESET)"

lint-frontend: ## Lint frontend code
	@echo "$(GREEN)Linting frontend code...$(RESET)"
	@cd $(FRONTEND_DIR) && npm run lint
	@echo "$(GREEN)✓ Frontend linting completed$(RESET)"

format: format-backend format-frontend ## Format all code

format-backend: ## Format backend code
	@echo "$(GREEN)Formatting backend code...$(RESET)"
	@cd $(BACKEND_DIR) && black src/ tests/ && isort src/ tests/
	@echo "$(GREEN)✓ Backend code formatted$(RESET)"

format-frontend: ## Format frontend code
	@echo "$(GREEN)Formatting frontend code...$(RESET)"
	@cd $(FRONTEND_DIR) && npm run lint -- --fix
	@echo "$(GREEN)✓ Frontend code formatted$(RESET)"

type-check: type-check-backend type-check-frontend ## Type check all code

type-check-backend: ## Type check backend code
	@echo "$(GREEN)Type checking backend code...$(RESET)"
	@cd $(BACKEND_DIR) && mypy src/ --ignore-missing-imports
	@echo "$(GREEN)✓ Backend type checking completed$(RESET)"

type-check-frontend: ## Type check frontend code
	@echo "$(GREEN)Type checking frontend code...$(RESET)"
	@cd $(FRONTEND_DIR) && npm run type-check
	@echo "$(GREEN)✓ Frontend type checking completed$(RESET)"

##@ Cleanup

clean: ## Clean temporary files and caches
	@echo "$(YELLOW)Cleaning temporary files...$(RESET)"
	@find . -type d -name "__pycache__" -exec rm -r {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete
	@find . -type f -name "*.pyo" -delete
	@find . -type d -name "*.egg-info" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name ".pytest_cache" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name ".mypy_cache" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name "htmlcov" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name ".next" -exec rm -r {} + 2>/dev/null || true
	@find . -type d -name "node_modules" -exec rm -r {} + 2>/dev/null || true
	@echo "$(GREEN)✓ Cleanup completed$(RESET)"

clean-docker: ## Stop and remove all containers, networks
	@echo "$(YELLOW)Cleaning Docker containers and networks...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) down --remove-orphans
	@echo "$(GREEN)✓ Docker cleanup completed$(RESET)"

clean-volumes: ## Remove all volumes (WARNING: Deletes all data)
	@echo "$(RED)WARNING: This will delete all data!$(RESET)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) down -v; \
		echo "$(GREEN)✓ Volumes removed$(RESET)"; \
	fi

clean-all: clean clean-docker ## Clean everything (files + Docker)

##@ Utilities

shell-backend: ## Open backend container shell
	@echo "$(GREEN)Opening backend shell...$(RESET)"
	$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec backend /bin/bash

shell-db: db-shell ## Alias for db-shell

caddy-trust: ## Install Caddy's local root CA into system trust store (macOS)
	@echo "$(GREEN)Installing Caddy local root CA...$(RESET)"
	@mkdir -p /tmp/caddy-trust
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) cp caddy:/data/caddy/pki/authorities/local/root.crt /tmp/caddy-trust/root.crt
	@if [ "$$(uname)" = "Darwin" ]; then \
		sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain /tmp/caddy-trust/root.crt; \
		echo "$(GREEN)✓ Caddy CA trusted (macOS). Restart your browser.$(RESET)"; \
	else \
		echo "$(YELLOW)Non-macOS: install /tmp/caddy-trust/root.crt into your OS trust store manually.$(RESET)"; \
	fi

caddy-untrust: ## Remove Caddy's local root CA from system trust store (macOS)
	@if [ "$$(uname)" = "Darwin" ] && [ -f /tmp/caddy-trust/root.crt ]; then \
		sudo security remove-trusted-cert -d /tmp/caddy-trust/root.crt && \
		echo "$(GREEN)✓ Caddy CA untrusted$(RESET)"; \
	else \
		echo "$(YELLOW)Nothing to remove (or non-macOS).$(RESET)"; \
	fi

health: ## Check health of all services
	@echo "$(GREEN)Checking service health...$(RESET)"
	@echo ""
	@echo "$(YELLOW)Caddy (entry point):$(RESET)"
	@curl -sk -f $(PUBLIC_URL)/caddy-health > /dev/null 2>&1 && echo "$(GREEN)✓ Caddy is healthy$(RESET)" || echo "$(RED)✗ Caddy is not responding$(RESET)"
	@echo ""
	@echo "$(YELLOW)Backend API (via Caddy):$(RESET)"
	@curl -sk -f $(PUBLIC_URL)/health > /dev/null 2>&1 && echo "$(GREEN)✓ Backend is healthy$(RESET)" || echo "$(RED)✗ Backend is not responding$(RESET)"
	@echo ""
	@echo "$(YELLOW)Frontend (via Caddy):$(RESET)"
	@curl -sk $(PUBLIC_URL) > /dev/null && echo "$(GREEN)✓ Frontend is healthy$(RESET)" || echo "$(RED)✗ Frontend is not responding$(RESET)"
	@echo ""
	@echo "$(YELLOW)PostgreSQL:$(RESET)"
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec -T postgres pg_isready -U user > /dev/null 2>&1 && echo "$(GREEN)✓ PostgreSQL is healthy$(RESET)" || echo "$(RED)✗ PostgreSQL is not responding$(RESET)"
	@echo ""
	@echo "$(YELLOW)Redis:$(RESET)"
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec -T redis redis-cli ping > /dev/null 2>&1 && echo "$(GREEN)✓ Redis is healthy$(RESET)" || echo "$(RED)✗ Redis is not responding$(RESET)"
	@echo ""
	@echo "$(YELLOW)Kafka:$(RESET)"
	@$(DOCKER_COMPOSE) -f $(DOCKER_COMPOSE_FILE) exec -T kafka kafka-broker-api-versions --bootstrap-server localhost:9092 > /dev/null 2>&1 && echo "$(GREEN)✓ Kafka is healthy$(RESET)" || echo "$(RED)✗ Kafka is not responding$(RESET)"
	@echo ""

stop: down ## Alias for down

start: up ## Alias for up

rebuild: clean-docker build up ## Rebuild and start all services

##@ Quick Start

quick-start: up-build db-migrate health ## Quick start: build, start, migrate, and check health
	@echo ""
	@echo "$(GREEN)========================================$(RESET)"
	@echo "$(GREEN)  ✓ AI Stock Analyzer is ready!$(RESET)"
	@echo "$(GREEN)========================================$(RESET)"
	@echo ""
	@echo "$(YELLOW)Services (all behind Caddy on $(PUBLIC_URL)):$(RESET)"
	@echo "  • App (frontend): $(PUBLIC_URL)"
	@echo "  • Backend API:    $(PUBLIC_URL)/api/v1"
	@echo "  • Health:         $(PUBLIC_URL)/health"
	@echo "  • GraphQL:        $(PUBLIC_URL)/api/v1/graphql"
	@echo "  • API Docs:       $(PUBLIC_URL)/docs"
	@echo ""
	@echo "$(YELLOW)First-time TLS setup (avoid browser warnings):$(RESET)"
	@echo "  make caddy-trust"
	@echo ""
	@echo "$(YELLOW)Useful commands:$(RESET)"
	@echo "  • View logs:      make logs"
	@echo "  • Check status:   make status"
	@echo "  • Stop services:  make down"
	@echo ""

##@ LLM Metrics (Production)

# Pull token / cost telemetry from the production backend. The backend
# exposes /api/v1/admin/llm-metrics which merges web + celery-worker
# Prometheus output. Requires .env.production with PROD_API_URL,
# ADMIN_EMAIL and ADMIN_PASSWORD. Example:
#
#   PROD_API_URL=https://ai-stock-analyzer-production.up.railway.app
#   ADMIN_EMAIL=admin@stockanalyzer.com
#   ADMIN_PASSWORD=*****
#
# .env.production is gitignored.
-include .env.production

PROD_API_URL ?= https://ai-stock-analyzer-production.up.railway.app

_llm-token:
	@curl -sk -X POST "$(PROD_API_URL)/api/v1/auth/login" \
	  -F "username=$$ADMIN_EMAIL" -F "password=$$ADMIN_PASSWORD" \
	  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])"

llm-summary: ## Snapshot of prod LLM token consumption + cost
	@TOKEN=$$( $(MAKE) -s _llm-token ); \
	curl -sk "$(PROD_API_URL)/api/v1/admin/llm-metrics" \
	  -H "Authorization: Bearer $$TOKEN" \
	  | python3 scripts/llm_metrics_summary.py --mode summary

llm-cost: ## Per (provider, model, operation) cost breakdown
	@TOKEN=$$( $(MAKE) -s _llm-token ); \
	curl -sk "$(PROD_API_URL)/api/v1/admin/llm-metrics" \
	  -H "Authorization: Bearer $$TOKEN" \
	  | python3 scripts/llm_metrics_summary.py --mode cost

llm-by-operation: ## Tokens per operation split by token type
	@TOKEN=$$( $(MAKE) -s _llm-token ); \
	curl -sk "$(PROD_API_URL)/api/v1/admin/llm-metrics" \
	  -H "Authorization: Bearer $$TOKEN" \
	  | python3 scripts/llm_metrics_summary.py --mode by-operation

llm-watch: ## Loop llm-summary every 30s (Ctrl-C to stop)
	@while true; do clear; $(MAKE) --no-print-directory llm-summary; sleep 30; done

llm-tokens-local: ## Same summary against local backend (no auth)
	@docker exec stock-analyzer-api curl -s http://localhost:8000/metrics \
	  | python3 scripts/llm_metrics_summary.py --mode summary

