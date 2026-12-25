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

.PHONY: verify verify-quick verify-fase1 verify-fase2 verify-fase3 verify-fase3-aws verify-fase4
verify: ## Verifica todas as fases entregues
	@$(VERIFY) all

verify-quick: ## Só as checagens estáticas
	@$(VERIFY) all --quick

verify-fase1: ## Verifica a Fase 1 e grava o resultado em docs/evidencias/fase1
	@$(VERIFY) fase1

verify-fase2: ## Verifica a Fase 2 (imagens, compose e cluster kind)
	@$(VERIFY) fase2

verify-fase3: ## Verifica a Fase 3 sem tocar na AWS (Terraform, pipelines, GitOps)
	@$(VERIFY) fase3

verify-fase3-aws: ## Fase 3 completa, inclusive o ambiente no ar (ENV=primary)
	@VERIFY_AWS=1 TF_ENV=$(ENV) $(VERIFY) fase3

verify-fase4: ## Verifica a Fase 4 (ponta a ponta no kind com make kind-up e make kind-obs)
	@$(VERIFY) fase4

.PHONY: images compose-up compose-obs-up compose-down compose-ps compose-logs sqs smoke kind-up kind-obs kind-grafana kind-forward kind-down
images: ## Gera as imagens dos três serviços
	@for s in $(SERVICES); do $(ENGINE) build -q -t localhost/solidarytech/$$s:dev $$s >/dev/null && echo "$$s ok"; done

compose-up: ## Sobe o ambiente local completo com compose
	$(COMPOSE) up -d --build

compose-obs-up: ## Sobe o ambiente local com observabilidade (Grafana em http://localhost:3000)
	OTEL_ENDPOINT=http://lgtm:4318 $(COMPOSE) --profile obs up -d --build --force-recreate

compose-down: ## Derruba o ambiente do compose e apaga os dados
	$(COMPOSE) --profile obs down -v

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

kind-obs: ## Instala a observabilidade no kind (Prometheus, Loki, Tempo, Grafana, coletor e self-healing)
	scripts/kind-obs.sh

kind-grafana: ## Abre o Grafana do kind em http://localhost:3000 (admin/admin)
	kubectl -n observability port-forward svc/grafana 3000:80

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

# Ambiente na AWS.
# Credenciais vêm do ambiente (AWS_PROFILE ou .academy/env); scripts/aws/tf.sh
# confere a conta contra allowed_account_ids antes de rodar o Terraform.
ENV ?= primary
KUBECONFIG_AWS := $(CURDIR)/.kube/$(ENV)

.PHONY: tf-bootstrap tf-plan tf-apply tf-destroy kubeconfig argocd-ui argocd-password argocd-status aws-smoke
tf-bootstrap: ## Cria o bucket do state (uma vez por conta)
	scripts/aws/tf.sh bootstrap apply

tf-plan: ## terraform plan do ambiente (ENV=primary|dr)
	scripts/aws/tf.sh $(ENV) plan

tf-apply: ## terraform apply do ambiente (ENV=primary|dr)
	scripts/aws/tf.sh $(ENV) apply

tf-destroy: ## Destrói o ambiente (ENV=primary|dr), removendo antes as apps e o ALB
	scripts/aws/pre-destroy.sh $(ENV)
	scripts/aws/tf.sh $(ENV) destroy

kubeconfig: ## Gera .kube/$(ENV) para o cluster do ambiente
	@mkdir -p .kube
	aws eks update-kubeconfig --kubeconfig $(KUBECONFIG_AWS) --region $$(terraform -chdir=terraform/envs/$(ENV) output -raw region 2>/dev/null || echo us-east-1) \
		--name $$(terraform -chdir=terraform/envs/$(ENV) output -raw cluster_name)
	@echo "export KUBECONFIG=$(KUBECONFIG_AWS)"

argocd-ui: ## Interface do ArgoCD em https://localhost:8443
	KUBECONFIG=$(KUBECONFIG_AWS) scripts/aws/argocd.sh ui

argocd-password: ## Senha inicial do admin do ArgoCD
	@KUBECONFIG=$(KUBECONFIG_AWS) scripts/aws/argocd.sh password

argocd-status: ## Sync e saúde das Applications
	@KUBECONFIG=$(KUBECONFIG_AWS) scripts/aws/argocd.sh status

aws-smoke: ## Fluxo básico pelo ALB do ambiente
	@host=$$(KUBECONFIG=$(KUBECONFIG_AWS) kubectl -n solidarytech get ingress solidarytech -o jsonpath='{.status.loadBalancer.ingress[0].hostname}'); \
	test -n "$$host" || { echo "Ingress ainda sem ALB"; exit 1; }; \
	SMOKE_SKIP_READY=1 scripts/smoke-test.sh http://$$host http://$$host http://$$host
