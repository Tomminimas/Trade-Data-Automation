.PHONY: help setup install lint test run migrate seed clean docker-build docker-run

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

setup: ## Install poetry and dependencies
	@echo "Setting up development environment..."
	@if ! command -v poetry &> /dev/null; then \
		echo "Installing Poetry..."; \
		curl -sSL https://install.python-poetry.org | python3 -; \
	fi
	@poetry install
	@echo "Setup complete! Run 'make run' to start the application."

install: ## Install dependencies only
	poetry install

lint: ## Run linting (ruff, black, mypy)
	@echo "Running linting..."
	poetry run ruff check app tests
	poetry run black --check app tests
	poetry run mypy app

lint-fix: ## Fix linting issues
	@echo "Fixing linting issues..."
	poetry run ruff check --fix app tests
	poetry run black app tests

test: ## Run tests
	@echo "Running tests..."
	poetry run pytest tests/ -v --cov=app --cov-report=html --cov-report=term

test-unit: ## Run unit tests only
	poetry run pytest tests/ -v -m "not integration"

test-integration: ## Run integration tests only
	poetry run pytest tests/ -v -m "integration"

run: ## Start all services locally
	@echo "Starting services..."
	docker-compose up -d postgres
	@echo "Waiting for database to be ready..."
	@sleep 5
	@echo "Starting FastAPI and Streamlit..."
	poetry run uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload &
	poetry run streamlit run ui/dashboard.py --server.port 8501 --server.baseUrlPath=/ui &
	@echo "Services started:"
	@echo "  - API: http://localhost:8000"
	@echo "  - UI: http://localhost:8501"
	@echo "  - Docs: http://localhost:8000/docs"

run-api: ## Start API only
	poetry run uvicorn app.api.main:app --host 0.0.0.0 --port 8000 --reload

run-ui: ## Start UI only
	poetry run streamlit run ui/dashboard.py --server.port 8501

migrate: ## Run database migrations
	@echo "Running database migrations..."
	poetry run alembic upgrade head

migrate-create: ## Create new migration (usage: make migrate-create MESSAGE="description")
	@if [ -z "$(MESSAGE)" ]; then \
		echo "Usage: make migrate-create MESSAGE=\"description\""; \
		exit 1; \
	fi
	poetry run alembic revision --autogenerate -m "$(MESSAGE)"

seed: ## Load seed data
	@echo "Loading seed data..."
	@if [ -f "infra/seed/seed_trades.sql" ]; then \
		poetry run python -c "from app.db import engine; exec(open('infra/seed/seed_trades.sql').read())"; \
	fi
	@echo "Seed data loaded!"

clean: ## Clean up temporary files
	@echo "Cleaning up..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	rm -rf .pytest_cache/
	rm -rf .coverage
	rm -rf htmlcov/
	rm -rf dist/
	rm -rf build/

docker-build: ## Build Docker image
	@echo "Building Docker image..."
	docker build -t trade-data-automation:latest .

docker-run: ## Run with Docker Compose
	@echo "Starting with Docker Compose..."
	docker-compose up -d

docker-stop: ## Stop Docker Compose services
	docker-compose down

docker-logs: ## Show Docker Compose logs
	docker-compose logs -f

docker-clean: ## Clean up Docker resources
	docker-compose down -v
	docker system prune -f

etl-run: ## Run ETL pipeline on sample data
	@echo "Running ETL pipeline..."
	poetry run python -m app.etl.pipeline --input ./sample_data/*.csv --export ./data/exports/

etl-validate: ## Validate sample data
	@echo "Validating sample data..."
	poetry run python -c "from app.etl.validate import validate_file; validate_file('./sample_data/sample_trades.csv')"

format: ## Format code with black and isort
	poetry run black app tests
	poetry run ruff check --fix app tests

pre-commit: ## Run pre-commit hooks
	poetry run pre-commit run --all-files

security: ## Run security checks
	@echo "Running security checks..."
	poetry run safety check
	poetry run bandit -r app/

docs: ## Generate documentation
	@echo "Generating documentation..."
	poetry run sphinx-build -b html docs/ docs/_build/html

benchmark: ## Run performance benchmarks
	@echo "Running benchmarks..."
	poetry run python scripts/benchmark.py

# dbt commands
dbt-deps: ## Install dbt dependencies
	@echo "Installing dbt dependencies..."
	poetry run dbt deps
	@echo "✅ dbt dependencies installed"

dbt-run: ## Run dbt models
	@echo "Running dbt models..."
	poetry run dbt run
	@echo "✅ dbt models built successfully"

dbt-test: ## Run dbt tests
	@echo "Running dbt tests..."
	poetry run dbt test
	@echo "✅ dbt tests completed"

dbt-docs: ## Generate and serve dbt documentation
	@echo "Generating dbt documentation..."
	poetry run dbt docs generate
	poetry run dbt docs serve --port 8080
	@echo "✅ dbt docs available at http://localhost:8080"

dbt-full: ## Run full dbt workflow (deps, run, test, docs)
	@echo "Running full dbt workflow..."
	@make dbt-deps
	@make dbt-run
	@make dbt-test
	@echo "✅ Full dbt workflow completed"

# Grafana commands
grafana-start: ## Start Grafana service
	@echo "Starting Grafana..."
	docker-compose up -d grafana
	@echo "✅ Grafana available at http://localhost:3000 (admin:admin123)"

grafana-restart: ## Restart Grafana service
	@echo "Restarting Grafana..."
	docker-compose restart grafana
	@echo "✅ Grafana restarted"

grafana-logs: ## Show Grafana logs
	docker-compose logs -f grafana

monitoring-stack: ## Start complete monitoring stack (Grafana + PostgreSQL)
	@echo "Starting monitoring stack..."
	docker-compose up -d postgres grafana
	@echo "✅ Monitoring stack started:"
	@echo "  - Grafana: http://localhost:3000 (admin:admin123)"
	@echo "  - PostgreSQL: localhost:5432"

deploy-check: ## Check deployment readiness
	@echo "Checking deployment readiness..."
	@echo "✓ Running Python tests..."
	@make test
	@echo "✓ Running linting..."
	@make lint
	@echo "✓ Running dbt tests..."
	@make dbt-test
	@echo "✓ Building Docker image..."
	@make docker-build
	@echo "✓ All checks passed! Ready for deployment."
