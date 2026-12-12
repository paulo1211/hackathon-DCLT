# Evidências

Resultados da verificação automatizada de cada fase. Os relatórios são gerados pelos scripts em
`scripts/verify` e servem de base para as evidências do relatório final.

| Comando | O que faz |
|---|---|
| `make verify-quick` | checagens estáticas: arquivos, documentação, dependências e lint |
| `make verify-fase1` | Fase 1 completa: varredura de dependências, testes e testes ponta a ponta |
| `make verify-fase2` | Fase 2 completa: build e varredura das imagens, compose e deploy num cluster kind |
| `make verify-fase3` | Fase 3 sem usar a AWS: Terraform, pipelines, GitOps e os bloqueios de segurança |
| `make verify-fase3-aws` | Fase 3 com o ambiente no ar: drift, tags, cluster, ArgoCD e fluxo pelo ALB |
| `make verify` | todas as fases entregues até agora |

Requisitos: `python3`, `go`, `uv`, `kubectl`, `terraform` e `docker` ou `podman`; para a parte na AWS,
o AWS CLI com credenciais da conta. Os scripts criam e removem sozinhos o
que usam: bancos temporários, o ambiente do compose e um cluster kind próprio.

Cada fase tem uma pasta própria, com:

- `ULTIMO.md`: resultado da última execução;
- um arquivo por execução, com data e hora no nome;
- `CHECKLIST.md`: os itens que precisam de conferência manual ou de captura de tela.

Cada linha do relatório indica a área verificada (por exemplo, idempotência ou migrações), o que foi
testado e o resultado.
