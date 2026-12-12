PY_SERVICES := ngo-service volunteer-service
SERVICES := ngo-service donation-service volunteer-service
PY_LINT := $(PY_SERVICES) scripts local
VERIFY := uv run -q --no-project --with pyyaml python3 scripts/verify/verify.py

ENGINE ?= $(shell command -v docker >/dev/null 2>&1 && echo docker || echo podman)
COMPOSE ?= $(shell if docker compose version >/dev/null 2>&1; then echo "docker compose"; \
	elif podman compose version >/dev/null 2>&1; then echo "podman compose"; else echo "uvx podman-compose"; fi)
KIND := go run sigs.k8s.io/kind@v0.33.0

.DEFAULT_GOAL := help

.PHONY: help
help: ## Lista os alvos disponíveis
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

.PHONY: verify verify-quick verify-fase1 verify-fase2
verify: ## Verifica todas as fases entregues
	@$(VERIFY) all

verify-quick: ## Só as checagens estáticas
	@$(VERIFY) all --quick

verify-fase1: ## Verifica a Fase 1 e grava o resultado em docs/evidencias/fase1
	@$(VERIFY) fase1

verify-fase2: ## Verifica a Fase 2 (imagens, compose e cluster kind)
	@$(VERIFY) fase2

.PHONY: images compose-up compose-down compose-ps compose-logs sqs smoke kind-up kind-forward kind-down
images: ## Gera as imagens dos três serviços
	@for s in $(SERVICES); do $(ENGINE) build -q -t localhost/solidarytech/$$s:dev $$s >/dev/null && echo "$$s ok"; done

compose-up: ## Sobe o ambiente local completo com compose
	$(COMPOSE) up -d --build

compose-down: ## Derruba o ambiente do compose e apaga os dados
	$(COMPOSE) down -v

compose-ps: ## Estado dos contêineres do compose
	$(COMPOSE) ps

compose-logs: ## Logs dos serviços (ex.: make compose-logs S=donation-service)
	$(COMPOSE) logs --tail=50 $(S)

sqs: ## Mostra e consome as mensagens da fila de doações (compose)
	@scripts/sqs-messages.sh "$(COMPOSE)"

smoke: ## Fluxo básico contra as portas 8081-8083 (compose ou kind-forward)
	@scripts/smoke-test.sh

kind-up: images ## Cria o cluster kind e faz o deploy do overlay local
	scripts/kind-up.sh

kind-forward: ## Expõe os serviços do kind em localhost:8081-8083
	@scripts/kind-forward.sh

kind-down: ## Apaga o cluster kind
	KIND_EXPERIMENTAL_PROVIDER=$(if $(filter podman,$(ENGINE)),podman,) $(KIND) delete cluster --name solidarytech

.PHONY: setup test lint fmt
setup: ## Cria os ambientes Python e baixa as dependências
	@for s in $(PY_SERVICES); do (cd $$s && uv venv -q --python 3.13 .venv && uv pip install -q --python .venv/bin/python -r requirements-dev.txt) && echo "$$s ok"; done
	@cd donation-service && go mod download && echo "donation-service ok"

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
