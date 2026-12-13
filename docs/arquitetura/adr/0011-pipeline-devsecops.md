# ADR 0011 - Pipeline de CI/CD e DevSecOps

Status: aceita
Data: 12/12/2026

## Contexto

Cada serviço precisa ser testado, analisado e publicado sem passo manual, e uma vulnerabilidade crítica
ou um segredo no código precisa bloquear a entrega.

## Decisão

- Um workflow reutilizável (`.github/workflows/service.yml`) e um workflow por serviço, disparado só
  quando a pasta do serviço muda.
- Estágios: testes com cobertura (com Postgres no CI), lint (golangci-lint e ruff), SAST (gosec e Bandit),
  SCA das dependências (Trivy), build da imagem, Trivy na imagem com bloqueio em HIGH e CRITICAL que têm
  correção, SBOM CycloneDX como artefato, push no ECR e commit da nova tag no overlay de produção.
- Push e commit só acontecem na `main`. Em pull request a pipeline só valida.
- Workflows à parte para Gitleaks no histórico inteiro, Terraform (fmt, validate, TFLint, Trivy, plan
  comentado no PR e apply manual com aprovação do environment `production`) e manifestos (kustomize,
  kubeconform e Trivy).
- Os resultados das ferramentas de segurança vão em SARIF para a aba Security do GitHub.
- As actions de terceiros são fixadas pelo SHA do commit. Trivy, Gitleaks, TFLint e kustomize rodam a
  partir de imagens ou binários com versão fixa, sem action intermediária.
- No AWS o CI assume roles via OIDC, uma para cada finalidade: push no ECR (só da `main`), plan
  (leitura) e apply (só no environment `production`).

## Consequências

A tag da imagem é o SHA do commit e os repositórios do ECR não aceitam sobrescrever tags, então o que
está no cluster sempre aponta para um commit. O GitOps recebe commits do `github-actions[bot]`; esses
commits não disparam outras pipelines.

Os achados MEDIUM e LOW do Trivy não bloqueiam. Os do Terraform ficam listados no relatório da
verificação e estão ligados a escolhas de custo, como chaves gerenciadas pela AWS em vez de chaves KMS
próprias em cada serviço.
