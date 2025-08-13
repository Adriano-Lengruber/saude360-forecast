# =============================================================================
# SAÚDE360 FORECAST - MAKEFILE
# =============================================================================

.PHONY: help install install-dev setup clean test lint format run-api run-ui run-all docker-build docker-up docker-down migrate seed-db backup-db restore-db logs deploy

# Configurações
PYTHON := python
PIP := pip
DOCKER_COMPOSE := docker-compose
PROJECT_NAME := saude360-forecast

# Cores para output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[1;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

# Help
help: ## Mostrar esta mensagem de ajuda
	@echo "$(BLUE)Saúde360 Forecast - Comandos Disponíveis$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'
	@echo ""

# Instalação e Setup
install: ## Instalar dependências de produção
	@echo "$(YELLOW)Instalando dependências de produção...$(NC)"
	$(PIP) install -r requirements.txt
	@echo "$(GREEN)Dependências instaladas com sucesso!$(NC)"

install-dev: ## Instalar dependências de desenvolvimento
	@echo "$(YELLOW)Instalando dependências de desenvolvimento...$(NC)"
	$(PIP) install -r requirements-dev.txt
	@echo "$(GREEN)Dependências de desenvolvimento instaladas!$(NC)"

setup: install-dev ## Setup completo do ambiente de desenvolvimento
	@echo "$(YELLOW)Configurando ambiente de desenvolvimento...$(NC)"
	@if [ ! -f .env ]; then \
		cp .env.example .env; \
		echo "$(GREEN)Arquivo .env criado a partir do .env.example$(NC)"; \
	else \
		echo "$(BLUE)Arquivo .env já existe$(NC)"; \
	fi
	@echo "$(YELLOW)Criando diretórios necessários...$(NC)"
	@mkdir -p logs data/raw data/processed models artifacts
	@echo "$(GREEN)Setup concluído! Lembre-se de configurar as variáveis no arquivo .env$(NC)"

# Limpeza
clean: ## Limpar arquivos temporários e cache
	@echo "$(YELLOW)Limpando arquivos temporários...$(NC)"
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type f -name ".coverage" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	@echo "$(GREEN)Limpeza concluída!$(NC)"

# Testes e Qualidade de Código
test: ## Executar todos os testes
	@echo "$(YELLOW)Executando testes...$(NC)"
	pytest tests/ -v --cov=src --cov-report=html --cov-report=term
	@echo "$(GREEN)Testes concluídos!$(NC)"

test-unit: ## Executar apenas testes unitários
	@echo "$(YELLOW)Executando testes unitários...$(NC)"
	pytest tests/unit/ -v

test-integration: ## Executar apenas testes de integração
	@echo "$(YELLOW)Executando testes de integração...$(NC)"
	pytest tests/integration/ -v

test-api: ## Executar testes da API
	@echo "$(YELLOW)Executando testes da API...$(NC)"
	pytest tests/api/ -v

lint: ## Executar linting do código
	@echo "$(YELLOW)Executando linting...$(NC)"
	flake8 src/ tests/
	mypy src/
	black --check src/ tests/
	isort --check-only src/ tests/
	@echo "$(GREEN)Linting concluído!$(NC)"

format: ## Formatar código automaticamente
	@echo "$(YELLOW)Formatando código...$(NC)"
	black src/ tests/
	isort src/ tests/
	@echo "$(GREEN)Código formatado!$(NC)"

security: ## Verificar vulnerabilidades de segurança
	@echo "$(YELLOW)Verificando segurança...$(NC)"
	bandit -r src/
	safety check
	@echo "$(GREEN)Verificação de segurança concluída!$(NC)"

# Execução da Aplicação
run-api: ## Executar API FastAPI
	@echo "$(YELLOW)Iniciando API FastAPI...$(NC)"
	uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

run-ui: ## Executar interface Streamlit
	@echo "$(YELLOW)Iniciando interface Streamlit...$(NC)"
	streamlit run src/ui/app.py --server.port 8501

run-all: ## Executar API e UI simultaneamente (requer tmux ou screen)
	@echo "$(YELLOW)Iniciando API e UI...$(NC)"
	@if command -v tmux >/dev/null 2>&1; then \
		tmux new-session -d -s api 'make run-api'; \
		tmux new-session -d -s ui 'make run-ui'; \
		echo "$(GREEN)API e UI iniciadas em sessões tmux separadas$(NC)"; \
		echo "$(BLUE)Use 'tmux attach -t api' ou 'tmux attach -t ui' para acessar$(NC)"; \
	else \
		echo "$(RED)tmux não encontrado. Execute 'make run-api' e 'make run-ui' em terminais separados$(NC)"; \
	fi

# Docker
docker-build: ## Construir imagens Docker
	@echo "$(YELLOW)Construindo imagens Docker...$(NC)"
	$(DOCKER_COMPOSE) build
	@echo "$(GREEN)Imagens construídas!$(NC)"

docker-up: ## Iniciar serviços com Docker Compose
	@echo "$(YELLOW)Iniciando serviços Docker...$(NC)"
	$(DOCKER_COMPOSE) up -d
	@echo "$(GREEN)Serviços iniciados!$(NC)"
	@echo "$(BLUE)API disponível em: http://localhost:8000$(NC)"
	@echo "$(BLUE)UI disponível em: http://localhost:8501$(NC)"
	@echo "$(BLUE)PostgreSQL disponível em: localhost:5432$(NC)"
	@echo "$(BLUE)MLflow disponível em: http://localhost:5000$(NC)"

docker-down: ## Parar serviços Docker
	@echo "$(YELLOW)Parando serviços Docker...$(NC)"
	$(DOCKER_COMPOSE) down
	@echo "$(GREEN)Serviços parados!$(NC)"

docker-logs: ## Ver logs dos serviços Docker
	$(DOCKER_COMPOSE) logs -f

docker-clean: ## Limpar containers e volumes Docker
	@echo "$(YELLOW)Limpando containers e volumes Docker...$(NC)"
	$(DOCKER_COMPOSE) down -v --remove-orphans
	docker system prune -f
	@echo "$(GREEN)Limpeza Docker concluída!$(NC)"

# Banco de Dados
migrate: ## Executar migrações do banco de dados
	@echo "$(YELLOW)Executando migrações...$(NC)"
	$(PYTHON) -m alembic upgrade head
	@echo "$(GREEN)Migrações concluídas!$(NC)"

migrate-create: ## Criar nova migração (use: make migrate-create MESSAGE="descrição")
	@echo "$(YELLOW)Criando nova migração...$(NC)"
	$(PYTHON) -m alembic revision --autogenerate -m "$(MESSAGE)"
	@echo "$(GREEN)Migração criada!$(NC)"

seed-db: ## Popular banco com dados de exemplo
	@echo "$(YELLOW)Populando banco com dados de exemplo...$(NC)"
	$(PYTHON) scripts/seed_database.py
	@echo "$(GREEN)Dados de exemplo inseridos!$(NC)"

backup-db: ## Fazer backup do banco de dados
	@echo "$(YELLOW)Fazendo backup do banco...$(NC)"
	@mkdir -p backups
	pg_dump $(DATABASE_URL) > backups/backup_$(shell date +%Y%m%d_%H%M%S).sql
	@echo "$(GREEN)Backup criado em backups/$(NC)"

restore-db: ## Restaurar banco de dados (use: make restore-db FILE=backup.sql)
	@echo "$(YELLOW)Restaurando banco de dados...$(NC)"
	psql $(DATABASE_URL) < $(FILE)
	@echo "$(GREEN)Banco restaurado!$(NC)"

# MLflow e Prefect
mlflow-server: ## Iniciar servidor MLflow
	@echo "$(YELLOW)Iniciando servidor MLflow...$(NC)"
	mlflow server --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./artifacts --host 0.0.0.0 --port 5000

prefect-server: ## Iniciar servidor Prefect
	@echo "$(YELLOW)Iniciando servidor Prefect...$(NC)"
	prefect server start

run-pipeline: ## Executar pipeline de ML (use: make run-pipeline PIPELINE=forecast)
	@echo "$(YELLOW)Executando pipeline $(PIPELINE)...$(NC)"
	$(PYTHON) -m src.ml.pipelines.$(PIPELINE)_pipeline
	@echo "$(GREEN)Pipeline concluído!$(NC)"

# Monitoramento e Logs
logs: ## Ver logs da aplicação
	tail -f logs/app.log

logs-api: ## Ver logs da API
	tail -f logs/api.log

logs-ml: ## Ver logs dos pipelines ML
	tail -f logs/ml.log

monitor: ## Iniciar monitoramento do sistema
	@echo "$(YELLOW)Iniciando monitoramento...$(NC)"
	$(PYTHON) scripts/monitor.py

# Deployment
deploy-staging: ## Deploy para ambiente de staging
	@echo "$(YELLOW)Fazendo deploy para staging...$(NC)"
	./scripts/deploy.sh staging
	@echo "$(GREEN)Deploy para staging concluído!$(NC)"

deploy-prod: ## Deploy para produção
	@echo "$(RED)⚠️  ATENÇÃO: Deploy para PRODUÇÃO!$(NC)"
	@read -p "Tem certeza? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	@echo "$(YELLOW)Fazendo deploy para produção...$(NC)"
	./scripts/deploy.sh production
	@echo "$(GREEN)Deploy para produção concluído!$(NC)"

# Documentação
docs: ## Gerar documentação
	@echo "$(YELLOW)Gerando documentação...$(NC)"
	sphinx-build -b html docs/ docs/_build/html
	@echo "$(GREEN)Documentação gerada em docs/_build/html/$(NC)"

docs-serve: ## Servir documentação localmente
	@echo "$(YELLOW)Servindo documentação...$(NC)"
	$(PYTHON) -m http.server 8080 --directory docs/_build/html

# Utilitários
check-env: ## Verificar variáveis de ambiente
	@echo "$(YELLOW)Verificando configuração do ambiente...$(NC)"
	@$(PYTHON) scripts/check_env.py

check-deps: ## Verificar dependências desatualizadas
	@echo "$(YELLOW)Verificando dependências...$(NC)"
	pip list --outdated

update-deps: ## Atualizar dependências (cuidado!)
	@echo "$(RED)⚠️  Atualizando dependências - pode quebrar compatibilidade!$(NC)"
	@read -p "Continuar? (y/N): " confirm && [ "$$confirm" = "y" ] || exit 1
	pip-review --auto
	pip freeze > requirements.txt

# Desenvolvimento
dev-setup: setup ## Alias para setup

dev-reset: clean docker-clean ## Reset completo do ambiente de desenvolvimento
	@echo "$(YELLOW)Resetando ambiente de desenvolvimento...$(NC)"
	rm -rf .env logs/* data/processed/* models/* artifacts/*
	@echo "$(GREEN)Ambiente resetado!$(NC)"

dev-status: ## Status do ambiente de desenvolvimento
	@echo "$(BLUE)=== Status do Ambiente de Desenvolvimento ===$(NC)"
	@echo "$(YELLOW)Python:$(NC) $(shell python --version)"
	@echo "$(YELLOW)Pip:$(NC) $(shell pip --version)"
	@echo "$(YELLOW)Docker:$(NC) $(shell docker --version 2>/dev/null || echo 'Não instalado')"
	@echo "$(YELLOW)Docker Compose:$(NC) $(shell docker-compose --version 2>/dev/null || echo 'Não instalado')"
	@echo "$(YELLOW)Arquivo .env:$(NC) $(shell [ -f .env ] && echo 'Existe' || echo 'Não existe')"
	@echo "$(YELLOW)Banco de dados:$(NC) $(shell $(PYTHON) -c "import psycopg2; print('Conectável')" 2>/dev/null || echo 'Não conectável')"

# Comandos de conveniência
all: clean install-dev test lint ## Executar pipeline completo de CI

ci: all ## Alias para pipeline de CI

quick-test: ## Teste rápido (sem coverage)
	pytest tests/ -x --tb=short

quick-start: docker-up ## Início rápido com Docker
	@echo "$(GREEN)Aplicação iniciada rapidamente!$(NC)"
	@echo "$(BLUE)Aguarde alguns segundos para os serviços iniciarem...$(NC)"
	@sleep 10
	@echo "$(GREEN)Pronto! Acesse:$(NC)"
	@echo "$(BLUE)  - API: http://localhost:8000$(NC)"
	@echo "$(BLUE)  - UI: http://localhost:8501$(NC)"

# Default target
.DEFAULT_GOAL := help