PY_SERVICES := ngo-service volunteer-service
PY_LINT := $(PY_SERVICES) scripts
VERIFY := python3 scripts/verify/verify.py

.DEFAULT_GOAL := help

.PHONY: help
help: ## Lista os alvos disponíveis
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

.PHONY: verify verify-quick verify-fase1
verify: ## Verifica todas as fases entregues
	@$(VERIFY) all

verify-quick: ## Só as checagens estáticas
	@$(VERIFY) all --quick

verify-fase1: ## Verifica a Fase 1 e grava o resultado em docs/evidencias/fase1
	@$(VERIFY) fase1

.PHONY: setup test lint fmt
setup: ## Cria os ambientes Python e baixa as dependências
	@for s in $(PY_SERVICES); do (cd $$s && uv venv -q --python 3.13 .venv && uv pip install -q --python .venv/bin/python -r requirements-dev.txt) && echo "✓ $$s"; done
	@cd donation-service && go mod download && echo "✓ donation-service"

test: ## Testes dos três serviços
	cd donation-service && go test -race -cover ./...
	cd ngo-service && .venv/bin/pytest --cov=.
	cd volunteer-service && .venv/bin/pytest --cov=.

lint: ## Lint do Go e do Python
	cd donation-service && test -z "$$(gofmt -l .)" && go vet ./...
	ngo-service/.venv/bin/ruff check $(PY_LINT)
	ngo-service/.venv/bin/ruff format --check $(PY_LINT)

fmt: ## Formata o código
	cd donation-service && gofmt -w .
	ngo-service/.venv/bin/ruff format $(PY_LINT)
	ngo-service/.venv/bin/ruff check --fix $(PY_LINT)
