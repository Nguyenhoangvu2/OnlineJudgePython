# ============================================
# ONLINE JUDGE PYTHON - MAKE COMMANDS
# ============================================
# Tác giả: Online Judge Team
# Mô tả: Các lệnh tiện ích để quản lý dự án
# ============================================

.PHONY: help build up down logs clean test lint format migrate seed setup

.DEFAULT_GOAL := help

# Colors for pretty output
GREEN  := $(shell tput -T xterm setaf 2 2>/dev/null || echo "")
YELLOW := $(shell tput -T xterm setaf 3 2>/dev/null || echo "")
RED    := $(shell tput -T xterm setaf 1 2>/dev/null || echo "")
BLUE   := $(shell tput -T xterm setaf 4 2>/dev/null || echo "")
CYAN   := $(shell tput -T xterm setaf 6 2>/dev/null || echo "")
RESET  := $(shell tput -T xterm sgr0 2>/dev/null || echo "")

# ============================================
# HELP
# ============================================
help: ## 📖 Hiển thị trợ giúp
	@echo "$(GREEN)╔══════════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(GREEN)║     ONLINE JUDGE PYTHON - MAKE COMMANDS                     ║$(RESET)"
	@echo "$(GREEN)╚══════════════════════════════════════════════════════════════╝$(RESET)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(CYAN)%-25s$(RESET) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)📌 Ví dụ sử dụng:$(RESET)"
	@echo "  make setup    # Khởi tạo toàn bộ dự án"
	@echo "  make up       # Khởi động services"
	@echo "  make logs     # Xem logs"
	@echo "  make down     # Dừng services"

# ============================================
# DOCKER COMMANDS
# ============================================
build: ## 🏗️ Build Docker images (production)
	@echo "$(BLUE)🏗️  Building Docker images...$(RESET)"
	docker-compose build
	@echo "$(GREEN)✅ Build completed$(RESET)"

build-dev: ## 🏗️ Build Docker images (development)
	@echo "$(BLUE)🏗️  Building development Docker images...$(RESET)"
	docker-compose -f docker-compose.dev.yml build
	@echo "$(GREEN)✅ Development build completed$(RESET)"

up: ## 🚀 Start all services (production)
	@echo "$(BLUE)🚀 Starting all services...$(RESET)"
	docker-compose up -d
	@echo "$(GREEN)✅ Services started$(RESET)"
	@echo ""
	@echo "$(YELLOW)📌 Access URLs:$(RESET)"
	@echo "  🌐 Frontend:     http://localhost:3000"
	@echo "  🔧 Backend API:  http://localhost:8000"
	@echo "  📚 API Docs:     http://localhost:8000/docs"
	@echo "  🐘 PGAdmin:      http://localhost:5050 (admin@oj.com / admin)"
	@echo ""

up-dev: ## 🚀 Start all services (development)
	@echo "$(BLUE)🚀 Starting development services...$(RESET)"
	docker-compose -f docker-compose.dev.yml up -d
	@echo "$(GREEN)✅ Development services started$(RESET)"
	@echo "$(YELLOW)🌐 Frontend: http://localhost:5173$(RESET)"

down: ## 🛑 Stop all services
	@echo "$(BLUE)🛑 Stopping all services...$(RESET)"
	docker-compose down
	@echo "$(GREEN)✅ Services stopped$(RESET)"

down-dev: ## 🛑 Stop development services
	@echo "$(BLUE)🛑 Stopping development services...$(RESET)"
	docker-compose -f docker-compose.dev.yml down
	@echo "$(GREEN)✅ Development services stopped$(RESET)"

down-volumes: ## 🗑️ Stop services and remove volumes (⚠️ DANGER)
	@echo "$(RED)⚠️  WARNING: This will delete all data!$(RESET)"
	@read -p "Type 'YES' to confirm: " confirm; \
	if [ "$$confirm" = "YES" ]; then \
		docker-compose down -v; \
		echo "$(GREEN)✅ Services stopped and volumes removed$(RESET)"; \
	else \
		echo "$(RED)❌ Operation cancelled$(RESET)"; \
	fi

logs: ## 📋 View logs from all services
	docker-compose logs -f

logs-backend: ## 📋 View backend logs
	docker-compose logs -f backend

logs-worker: ## 📋 View celery worker logs
	docker-compose logs -f celery_worker

logs-frontend: ## 📋 View frontend logs
	docker-compose logs -f frontend

ps: ## 🔍 Show running services
	docker-compose ps

restart: down up ## 🔄 Restart all services

# ============================================
# DATABASE COMMANDS
# ============================================
db-init: ## 🗄️ Initialize database (create tables)
	@echo "$(BLUE)🗄️  Initializing database...$(RESET)"
	docker-compose exec backend python scripts/init_db.py
	@echo "$(GREEN)✅ Database initialized$(RESET)"

db-migrate: ## 📦 Run database migrations
	@echo "$(BLUE)📦 Running migrations...$(RESET)"
	docker-compose exec backend alembic upgrade head
	@echo "$(GREEN)✅ Migrations applied$(RESET)"

db-make-migration: ## 📝 Create new migration
	@read -p "Migration message: " msg; \
	docker-compose exec backend alembic revision --autogenerate -m "$$msg"

db-seed: ## 🌱 Seed sample data
	@echo "$(BLUE)🌱 Seeding sample data...$(RESET)"
	docker-compose exec backend python scripts/seed_data.py
	@echo "$(GREEN)✅ Sample data seeded$(RESET)"

db-reset: down-volumes up db-init db-seed ## 🔄 Reset database completely
	@echo "$(GREEN)✅ Database reset completed$(RESET)"

db-shell: ## 🐘 Open PostgreSQL shell
	docker-compose exec postgres psql -U ${DB_USER:-judge} -d ${DB_NAME:-onlinejudge}

db-backup: ## 💾 Backup database
	@mkdir -p backups
	@docker-compose exec -T postgres pg_dump -U ${DB_USER:-judge} ${DB_NAME:-onlinejudge} > backups/backup_$$(date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)✅ Database backup created in backups/$(RESET)"

# ============================================
# BACKEND COMMANDS
# ============================================
backend-shell: ## 🐍 Open Python shell in backend
	docker-compose exec backend python

backend-test: ## 🧪 Run backend tests
	@echo "$(BLUE)🧪 Running backend tests...$(RESET)"
	docker-compose exec backend pytest tests/ -v --cov=app --cov-report=html
	@echo "$(GREEN)✅ Tests completed$(RESET)"
	@echo "$(YELLOW)Coverage report: backend/htmlcov/index.html$(RESET)"

backend-lint: ## 🔍 Lint backend code
	@echo "$(BLUE)🔍 Linting backend code...$(RESET)"
	docker-compose exec backend ruff check .
	docker-compose exec backend mypy app/ --ignore-missing-imports
	@echo "$(GREEN)✅ Linting completed$(RESET)"

backend-format: ## 🎨 Format backend code
	@echo "$(BLUE)🎨 Formatting backend code...$(RESET)"
	docker-compose exec backend black app/ --line-length 100
	docker-compose exec backend isort app/ --profile black
	@echo "$(GREEN)✅ Formatting completed$(RESET)"

backend-requirements: ## 📦 Update requirements.txt
	@echo "$(BLUE)📦 Updating requirements...$(RESET)"
	docker-compose exec backend pip freeze > backend/requirements.txt
	@echo "$(GREEN)✅ Requirements updated$(RESET)"

# ============================================
# FRONTEND COMMANDS
# ============================================
frontend-install: ## 📦 Install frontend dependencies
	@echo "$(BLUE)📦 Installing frontend dependencies...$(RESET)"
	docker-compose run --rm frontend npm install
	@echo "$(GREEN)✅ Dependencies installed$(RESET)"

frontend-build: ## 🏗️ Build frontend for production
	@echo "$(BLUE)🏗️  Building frontend...$(RESET)"
	docker-compose run --rm frontend npm run build
	@echo "$(GREEN)✅ Frontend built$(RESET)"

frontend-lint: ## 🔍 Lint frontend code
	@echo "$(BLUE)🔍 Linting frontend code...$(RESET)"
	docker-compose run --rm frontend npm run lint
	@echo "$(GREEN)✅ Linting completed$(RESET)"

frontend-dev: ## 🚀 Run frontend in development mode
	@echo "$(BLUE)🚀 Starting frontend dev server...$(RESET)"
	cd frontend && npm run dev

# ============================================
# PLAGIARISM COMMANDS
# ============================================
plagiarism-scan: ## 🔍 Run plagiarism scan for all problems
	@echo "$(BLUE)🔍 Running plagiarism scan...$(RESET)"
	docker-compose exec backend python scripts/run_plagiarism_scan.py
	@echo "$(GREEN)✅ Plagiarism scan completed$(RESET)"

plagiarism-test: ## 🧪 Test plagiarism detection module
	@echo "$(BLUE)🧪 Testing plagiarism detection...$(RESET)"
	python scripts/test_plagiarism.py
	@echo "$(GREEN)✅ Plagiarism test completed$(RESET)"

# ============================================
# BENCHMARK & TESTING
# ============================================
benchmark: ## ⚡ Run performance benchmark
	@echo "$(BLUE)⚡ Running performance benchmark...$(RESET)"
	docker-compose exec backend python scripts/benchmark.py
	@echo "$(GREEN)✅ Benchmark completed$(RESET)"

stress-test: ## 💪 Run stress test
	@echo "$(BLUE)💪 Running stress test...$(RESET)"
	docker-compose exec backend python scripts/stress_test.py
	@echo "$(GREEN)✅ Stress test completed$(RESET)"

security-test: ## 🔒 Run security tests
	@echo "$(BLUE)🔒 Running security tests...$(RESET)"
	docker-compose exec backend python scripts/security_test.py
	@echo "$(GREEN)✅ Security test completed$(RESET)"

# ============================================
# CLEANUP
# ============================================
clean: ## 🧹 Clean temporary files
	@echo "$(BLUE)🧹 Cleaning temporary files...$(RESET)"
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "node_modules" -exec rm -rf {} + 2>/dev/null || true
	rm -rf .coverage htmlcov/ 2>/dev/null || true
	rm -rf backend/htmlcov/ 2>/dev/null || true
	rm -rf frontend/dist/ 2>/dev/null || true
	@echo "$(GREEN)✅ Cleanup completed$(RESET)"

clean-docker: ## 🧹 Clean Docker resources
	@echo "$(BLUE)🧹 Cleaning Docker resources...$(RESET)"
	docker system prune -f
	docker volume prune -f
	@echo "$(GREEN)✅ Docker cleanup completed$(RESET)"

# ============================================
# INFO
# ============================================
info: ## ℹ️ Show project information
	@echo "$(GREEN)╔══════════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(GREEN)║              ONLINE JUDGE PYTHON - PROJECT INFO              ║$(RESET)"
	@echo "$(GREEN)╚══════════════════════════════════════════════════════════════╝$(RESET)"
	@echo ""
	@echo "$(YELLOW)📁 Project Root:$(RESET) $(PWD)"
	@echo "$(YELLOW)🐳 Docker Compose:$(RESET) $$(docker-compose version --short 2>/dev/null || echo 'Not installed')"
	@echo "$(YELLOW)🐍 Python:$(RESET) $$(python --version 2>/dev/null || echo 'Not installed')"
	@echo "$(YELLOW)📦 Node:$(RESET) $$(node --version 2>/dev/null || echo 'Not installed')"
	@echo ""
	@echo "$(CYAN)📊 Running Containers:$(RESET)"
	@docker-compose ps --services --filter "status=running" 2>/dev/null | sed 's/^/  - /' || echo "  No running containers"
	@echo ""
	@echo "$(CYAN)📈 Database Stats:$(RESET)"
	@docker-compose exec -T postgres psql -U ${DB_USER:-judge} -d ${DB_NAME:-onlinejudge} -c "SELECT 'Users: ' || COUNT(*) FROM users;" 2>/dev/null || echo "  Database not ready"
	@echo ""

# ============================================
# SETUP (ALL-IN-ONE)
# ============================================
setup: build up db-init db-seed ## 🚀 Complete setup (build + up + init + seed)
	@echo ""
	@echo "$(GREEN)╔══════════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(GREEN)║                    🎉 SETUP COMPLETE! 🎉                     ║$(RESET)"
	@echo "$(GREEN)╚══════════════════════════════════════════════════════════════╝$(RESET)"
	@echo ""
	@echo "$(YELLOW)📌 Access URLs:$(RESET)"
	@echo "  🌐 Frontend:     http://localhost:3000"
	@echo "  🔧 Backend API:  http://localhost:8000"
	@echo "  📚 API Docs:     http://localhost:8000/docs"
	@echo ""
	@echo "$(YELLOW)🔑 Default Accounts:$(RESET)"
	@echo "  👑 Admin:    admin / admin123"
	@echo "  👨‍🏫 Teacher:  teacher / teacher123"
	@echo "  👨‍🎓 Student:  student1 / student123"
	@echo ""
	@echo "$(GREEN)🚀 Happy coding!$(RESET)"

setup-dev: build-dev up-dev db-init db-seed ## 🚀 Development setup
	@echo ""
	@echo "$(GREEN)╔══════════════════════════════════════════════════════════════╗$(RESET)"
	@echo "$(GREEN)║              🎉 DEVELOPMENT SETUP COMPLETE! 🎉               ║$(RESET)"
	@echo "$(GREEN)╚══════════════════════════════════════════════════════════════╝$(RESET)"
	@echo ""
	@echo "$(YELLOW)📌 Access URLs:$(RESET)"
	@echo "  🌐 Frontend:     http://localhost:5173"
	@echo "  🔧 Backend API:  http://localhost:8000"
	@echo "  📚 API Docs:     http://localhost:8000/docs"
	@echo ""

# ============================================
# PRODUCTION DEPLOYMENT
# ============================================
deploy: ## 🚢 Deploy to production
	@echo "$(BLUE)🚢 Deploying to production...$(RESET)"
	@echo "$(YELLOW)⚠️  Make sure .env is configured for production!$(RESET)"
	@read -p "Continue? (y/N): " confirm; \
	if [ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ]; then \
		docker-compose -f docker-compose.yml down; \
		docker-compose -f docker-compose.yml pull; \
		docker-compose -f docker-compose.yml up -d; \
		echo "$(GREEN)✅ Deployment completed$(RESET)"; \
	else \
		echo "$(RED)❌ Deployment cancelled$(RESET)"; \
	fi

# ============================================
# HEALTH CHECK
# ============================================
health: ## 🏥 Check system health
	@echo "$(BLUE)🏥 Checking system health...$(RESET)"
	@echo ""
	@echo "$(CYAN)Backend:$(RESET)"
	@curl -s http://localhost:8000/health || echo "  ❌ Backend not responding"
	@echo ""
	@echo "$(CYAN)Frontend:$(RESET)"
	@curl -s http://localhost:3000/health || echo "  ❌ Frontend not responding"
	@echo ""
	@echo "$(CYAN)Database:$(RESET)"
	@docker-compose exec -T postgres pg_isready -U ${DB_USER:-judge} && echo "  ✅ Database is ready" || echo "  ❌ Database not ready"
	@echo ""
	@echo "$(CYAN)Redis:$(RESET)"
	@docker-compose exec -T redis redis-cli ping && echo "  ✅ Redis is ready" || echo "  ❌ Redis not ready"
	@echo ""

# ============================================
# UTILITY
# ============================================
env-check: ## 🔍 Check environment variables
	@echo "$(BLUE)🔍 Checking environment variables...$(RESET)"
	@echo "  DATABASE_URL: $(if $(DATABASE_URL),✅,❌ Not set)"
	@echo "  REDIS_URL: $(if $(REDIS_URL),✅,❌ Not set)"
	@echo "  SECRET_KEY: $(if $(SECRET_KEY),✅,❌ Not set)"
	@echo "  DEBUG: $(DEBUG)"

git-status: ## 📊 Show git status
	git status
	git log --oneline -5

# ============================================
# END
# ============================================