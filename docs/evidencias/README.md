# Evidências

Resultados da verificação automatizada de cada fase. Os relatórios são gerados pelos scripts em
`scripts/verify` e servem de base para as evidências do relatório final.

| Comando | O que faz |
|---|---|
| `make verify-quick` | checagens estáticas: arquivos, documentação, dependências e lint |
| `make verify-fase1` | Fase 1 completa: varredura de dependências, testes e testes ponta a ponta |
| `make verify-fase2` | Fase 2 completa: build e varredura das imagens, compose e deploy num cluster kind |
| `make verify` | todas as fases entregues até agora |

Requisitos: `python3`, `go`, `uv`, `kubectl` e `docker` ou `podman`. Os scripts criam e removem sozinhos o
que usam: bancos temporários, o ambiente do compose e um cluster kind próprio.

Cada fase tem uma pasta própria, com:

- `ULTIMO.md`: resultado da última execução;
- um arquivo por execução, com data e hora no nome;
- `CHECKLIST.md`: os itens que precisam de conferência manual ou de captura de tela.

Cada linha do relatório indica a área verificada (por exemplo, idempotência ou migrações), o que foi
testado e o resultado.
