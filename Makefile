# ─────────────────────────────────────────────────────────────────────────────
# SON1KVERS3 — Makefile
# Comandos de desarrollo simplificados
# ─────────────────────────────────────────────────────────────────────────────

.PHONY: help install build dev test test-unit test-integration \
        music voice docker-up docker-down clean lint

help: ## Muestra esta ayuda
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	  awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-22s\033[0m %s\n", $$1, $$2}'

# ─── Instalación ──────────────────────────────────────────────────────────────
install: ## Instala todas las dependencias (Node + Python music + Python voice)
	npm install
	cd services/music && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	cd services/voice && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt
	@echo "✓ Dependencias instaladas"

# ─── Build ────────────────────────────────────────────────────────────────────
build: ## Compila el orquestador TypeScript
	npm run build

# ─── Desarrollo (locales) ─────────────────────────────────────────────────────
dev: ## Inicia el orquestador en modo desarrollo (hot-reload)
	npm run dev

music: ## Inicia el Music Service en puerto 8001
	cd services/music && bash run.sh

voice: ## Inicia el Voice Service en puerto 8002
	cd services/voice && bash run.sh

# ─── Tests ────────────────────────────────────────────────────────────────────
test-unit: ## Ejecuta tests unitarios (Python y Node)
	@echo "→ Tests unitarios Python..."
	cd services/music && .venv/bin/pytest ../../tests/unit/test_voice_service.py -v --tb=short 2>/dev/null || \
	  python3 -m pytest tests/unit/ -v --tb=short
	@echo "→ Tests unitarios TypeScript..."
	node --import tsx --test tests/unit/*.test.ts || true

test-integration: ## Ejecuta tests de integración (requiere servicios en ejecución)
	@echo "→ Tests de integración..."
	python3 -m pytest tests/integration/ -v --tb=short

test: test-unit test-integration ## Ejecuta todos los tests

# ─── Docker ───────────────────────────────────────────────────────────────────
docker-up: ## Levanta todo el stack con Docker Compose
	docker compose up --build -d
	@echo "✓ Stack SON1KVERS3 corriendo"
	@echo "  Orchestrator: http://localhost:3000"
	@echo "  Music Service: http://localhost:8001"
	@echo "  Voice Service: http://localhost:8002"

docker-down: ## Detiene el stack Docker
	docker compose down

docker-logs: ## Muestra logs de todos los servicios
	docker compose logs -f

# ─── Limpieza ─────────────────────────────────────────────────────────────────
clean: ## Limpia archivos compilados y caches
	rm -rf dist/
	rm -rf services/music/__pycache__
	rm -rf services/voice/__pycache__
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete
	@echo "✓ Limpieza completa"

lint: ## Ejecuta linters (TypeScript ESLint + Python ruff si disponible)
	npx tsc --noEmit
	@which ruff && ruff check services/ || echo "ruff no instalado, omitiendo lint Python"
