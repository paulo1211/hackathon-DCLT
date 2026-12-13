# Verificação - Fase 3: IaC, CI/CD, DevSecOps e GitOps

- **Executado em:** 12/12/2026 19:56:14 (28s)
- **Commit:** `97b3c49 + alterações não commitadas`
- **Resultado:** 116/119 aprovados, 0 falhas, 3 avisos

| Resultado | Área | Verificação | Detalhe |
|---|---|---|---|
| ok | Ambiente | [Pré-requisitos] Terraform disponível |  |
| ok | Ambiente | [Pré-requisitos] kubectl disponível |  |
| ok | Ambiente | [Pré-requisitos] Docker ou Podman disponível | podman |
| ok | Terraform | [Terraform: estrutura e política de tags] stack bootstrap |  |
| ok | Terraform | [Terraform: estrutura e política de tags] stack envs/primary |  |
| ok | Terraform | [Terraform: estrutura e política de tags] stack envs/dr |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo networking |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo eks |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo rds |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo sqs |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo dynamodb |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo ecr |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo budgets |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo github-oidc |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo alb-controller |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo argocd |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulo app-config |  |
| ok | Terraform | [Terraform: estrutura e política de tags] módulos com versão mínima e providers fixados |  |
| ok | Tags | [Terraform: estrutura e política de tags] primary: default_tags com Project, Environment e CostCenter |  |
| ok | Tags | [Terraform: estrutura e política de tags] primary: validação impede tag obrigatória vazia |  |
| ok | Tags | [Terraform: estrutura e política de tags] primary: valores Project=SolidaryTech, Environment=Production, CostCenter=NGO-Core |  |
| ok | Conta AWS | [Terraform: estrutura e política de tags] primary: provider travado em allowed_account_ids |  |
| ok | State | [Terraform: estrutura e política de tags] primary: backend S3 com lock nativo e criptografia |  |
| ok | Terraform | [Terraform: estrutura e política de tags] primary: .terraform.lock.hcl versionado |  |
| ok | Tags | [Terraform: estrutura e política de tags] dr: default_tags com Project, Environment e CostCenter |  |
| ok | Tags | [Terraform: estrutura e política de tags] dr: validação impede tag obrigatória vazia |  |
| ok | Tags | [Terraform: estrutura e política de tags] dr: valores Project=SolidaryTech, Environment=Production, CostCenter=NGO-Core |  |
| ok | Conta AWS | [Terraform: estrutura e política de tags] dr: provider travado em allowed_account_ids |  |
| ok | State | [Terraform: estrutura e política de tags] dr: backend S3 com lock nativo e criptografia |  |
| ok | Terraform | [Terraform: estrutura e política de tags] dr: .terraform.lock.hcl versionado |  |
| ok | State | [Terraform: estrutura e política de tags] bucket do state versionado, com KMS, sem acesso público e só HTTPS |  |
| ok | Rede | [Terraform: estrutura e política de tags] VPC em 2 ou mais zonas com subnets públicas e privadas |  |
| ok | Rede | [Terraform: estrutura e política de tags] NAT Gateway único configurável (FinOps) |  |
| ok | Rede | [Terraform: estrutura e política de tags] VPC Endpoints de gateway para S3 e DynamoDB |  |
| ok | Rede | [Terraform: estrutura e política de tags] security group padrão da VPC sem regras |  |
| ok | EKS | [Terraform: estrutura e política de tags] modo AWS Academy (use_lab_role) e roles próprias |  |
| ok | EKS | [Terraform: estrutura e política de tags] NetworkPolicy aplicada pelo vpc-cni |  |
| ok | EKS | [Terraform: estrutura e política de tags] Secrets do Kubernetes criptografados com KMS |  |
| ok | EKS | [Terraform: estrutura e política de tags] IMDSv2 obrigatório nos nós |  |
| ok | EKS | [Terraform: estrutura e política de tags] Pod Identity por ServiceAccount |  |
| ok | EKS | [Terraform: estrutura e política de tags] logs do control plane com retenção |  |
| ok | RDS | [Terraform: estrutura e política de tags] PostgreSQL 16, criptografado e privado |  |
| ok | RDS | [Terraform: estrutura e política de tags] backup automático de 7 dias e Multi-AZ parametrizável |  |
| ok | RDS | [Terraform: estrutura e política de tags] TLS obrigatório (rds.force_ssl) |  |
| ok | RDS | [Terraform: estrutura e política de tags] acesso só a partir do cluster |  |
| ok | SQS | [Terraform: estrutura e política de tags] fila com DLQ após 5 tentativas |  |
| ok | SQS | [Terraform: estrutura e política de tags] criptografia e política que exige TLS |  |
| ok | DynamoDB | [Terraform: estrutura e política de tags] GSI ngo_id-index, sob demanda, PITR e SSE |  |
| ok | ECR | [Terraform: estrutura e política de tags] tags imutáveis, scan no push e lifecycle |  |
| ok | ECR | [Terraform: estrutura e política de tags] replicação para a região de DR |  |
| ok | FinOps | [Terraform: estrutura e política de tags] orçamento mensal com alertas em 50/80/100% e previsão |  |
| ok | CI/CD | [Terraform: estrutura e política de tags] GitHub Actions via OIDC, sem chave fixa |  |
| ok | CI/CD | [Terraform: estrutura e política de tags] apply só pelo environment production |  |
| ok | Segredos | [Terraform: estrutura e política de tags] senhas no Secrets Manager e no cluster, fora do Git |  |
| ok | Segredos | [Terraform: estrutura e política de tags] .gitignore cobre tfvars, state, backend.hcl e .academy |  |
| ok | Segredos | [Terraform: estrutura e política de tags] nenhum tfvars, state ou credencial versionado |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow service.yml |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow ngo-service.yml |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow donation-service.yml |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow volunteer-service.yml |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow security.yml |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow terraform.yml |  |
| ok | CI/CD | [Pipelines (GitHub Actions)] workflow manifests.yml |  |
| ok | Supply chain | [Pipelines (GitHub Actions)] actions fixadas por SHA (39) |  |
| ok | Supply chain | [Pipelines (GitHub Actions)] permissões mínimas por padrão (contents: read) |  |
| ok | CI | [Pipelines (GitHub Actions)] testes com cobertura |  |
| ok | CI | [Pipelines (GitHub Actions)] lint (golangci-lint / ruff) |  |
| ok | CI | [Pipelines (GitHub Actions)] SAST (gosec / bandit) |  |
| ok | CI | [Pipelines (GitHub Actions)] SCA (Trivy nas dependências) |  |
| ok | CI | [Pipelines (GitHub Actions)] build da imagem |  |
| ok | CI | [Pipelines (GitHub Actions)] Trivy na imagem com bloqueio HIGH/CRITICAL |  |
| ok | CI | [Pipelines (GitHub Actions)] SBOM CycloneDX |  |
| ok | CI | [Pipelines (GitHub Actions)] push no ECR só na main |  |
| ok | CI | [Pipelines (GitHub Actions)] commit da nova tag no overlay (GitOps) |  |
| ok | CI | [Pipelines (GitHub Actions)] relatórios SARIF na aba Security |  |
| ok | CI | [Pipelines (GitHub Actions)] aviso de falha por webhook |  |
| ok | CI | [Pipelines (GitHub Actions)] ngo-service: só roda quando o serviço muda (paths) |  |
| ok | CI | [Pipelines (GitHub Actions)] donation-service: só roda quando o serviço muda (paths) |  |
| ok | CI | [Pipelines (GitHub Actions)] volunteer-service: só roda quando o serviço muda (paths) |  |
| ok | Segredos | [Pipelines (GitHub Actions)] Gitleaks no histórico em push e PR |  |
| ok | IaC | [Pipelines (GitHub Actions)] pipeline Terraform: fmt -check |  |
| ok | IaC | [Pipelines (GitHub Actions)] pipeline Terraform: validate |  |
| ok | IaC | [Pipelines (GitHub Actions)] pipeline Terraform: TFLint |  |
| ok | IaC | [Pipelines (GitHub Actions)] pipeline Terraform: Trivy no IaC com bloqueio |  |
| ok | IaC | [Pipelines (GitHub Actions)] pipeline Terraform: plan comentado no PR |  |
| ok | IaC | [Pipelines (GitHub Actions)] pipeline Terraform: apply manual com aprovação (environment production) |  |
| ok | GitOps | [Pipelines (GitHub Actions)] pipeline de manifestos: kustomize, kubeconform e Trivy |  |
| ok | Repositório | [Pipelines (GitHub Actions)] Dependabot (Go, pip, Docker, Actions, Terraform) |  |
| ok | Repositório | [Pipelines (GitHub Actions)] pre-commit com Gitleaks |  |
| ok | GitOps | [GitOps (ArgoCD)] Applications: platform e os três serviços | donation-service, ngo-service, platform, volunteer-service |
| ok | GitOps | [GitOps (ArgoCD)] sync automático com prune e selfHeal |  |
| ok | GitOps | [GitOps (ArgoCD)] sync-wave: platform antes dos serviços |  |
| ok | GitOps | [GitOps (ArgoCD)] Applications no projeto restrito solidarytech |  |
| ok | GitOps | [GitOps (ArgoCD)] migrações como hook PreSync |  |
| ok | Segredos | [GitOps (ArgoCD)] nenhum Secret nos manifestos de produção |  |
| ok | GitOps | [GitOps (ArgoCD)] Namespace de produção fica com o Terraform |  |
| ok | GitOps | [GitOps (ArgoCD)] donation-service: recursos AWS do ConfigMap aws-resources |  |
| ok | GitOps | [GitOps (ArgoCD)] donation-service: NetworkPolicy libera o agente da Pod Identity |  |
| ok | GitOps | [GitOps (ArgoCD)] volunteer-service: recursos AWS do ConfigMap aws-resources |  |
| ok | GitOps | [GitOps (ArgoCD)] volunteer-service: NetworkPolicy libera o agente da Pod Identity |  |
| ok | GitOps | [GitOps (ArgoCD)] imagens de produção apontam para o ECR | ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/solidarytech/ngo-service:latest, ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/solidarytech/donation-service:latest, ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/solidarytech/volunteer-service:latest |
| aviso | GitOps | [GitOps (ArgoCD)] overlays ainda sem a tag publicada pela pipeline | a primeira execução na main grava registro e tag |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform fmt |  |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform validate bootstrap | Success! The configuration is valid. |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform validate envs/primary | Success! The configuration is valid. |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform validate envs/dr | Success! The configuration is valid. |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] TFLint (regras recommended e AWS) |  |
| ok | IaC | [Terraform: fmt, validate, TFLint e Trivy] Trivy: nenhum achado HIGH/CRITICAL no Terraform | in.tf │ terraform │         0         │
├────────────────────────────┼───────────┼───────────────────┤
│ modules/rds/main.tf        │ terraform │         0         │
└────────────────────────────┴───────────┴───────────────────┘
Legend:
- '-': Not scanned
- '0': Clean (no security findings detected) |
| ok | Manifestos | [Manifestos] kustomize build (11 overlays) |  |
| ok | Manifestos | [Manifestos] kubeconform, inclusive Applications do ArgoCD | Summary: 77 resources found in 11 files - Valid: 77, Invalid: 0, Errors: 0, Skipped: 0 |
| ok | Manifestos | [Manifestos] Trivy: nenhum achado HIGH/CRITICAL nos manifestos de produção | ──────────┼────────────┼───────────────────┤
│ gitops_argocd_primary.yaml                             │ kubernetes │         0         │
└────────────────────────────────────────────────────────┴────────────┴───────────────────┘
Legend:
- '-': Not scanned
- '0': Clean (no security findings detected) |
| ok | CI/CD | [Pipelines e DevSecOps] actionlint nos workflows |  |
| ok | Segredos | [Pipelines e DevSecOps] Gitleaks: nenhum segredo no histórico do Git | [90m10:56PM[0m [32mINF[0m [1mno leaks found[0m |
| ok | SAST | [Pipelines e DevSecOps] golangci-lint (com gosec) no donation-service | 0 issues. |
| ok | SAST | [Pipelines e DevSecOps] Bandit nos serviços Python (severidade média ou maior) |  |
| ok | Segredos | [Bloqueios do CI com exemplos plantados] Gitleaks barra uma chave AWS plantada |  |
| ok | IaC | [Bloqueios do CI com exemplos plantados] Trivy barra bucket público e SSH aberto plantados |  |
| aviso | GitHub | [GitHub] nenhuma execução na main ainda |  |
| aviso | AWS | [GitHub] ambiente na AWS não conferido | use make verify-fase3-aws com o ambiente no ar |

## Saídas das ferramentas

<details><summary>Trivy no Terraform (achados MEDIUM/LOW aceitos)</summary>

```text
AWS-0017 (LOW): Log group is not encrypted.
AWS-0025 (LOW): Table encryption explicitly uses the default KMS key.
AWS-0033 (LOW): Repository is not encrypted using KMS.
AWS-0038 (MEDIUM): Control plane controller manager logging is not enabled.
AWS-0038 (MEDIUM): Control plane scheduler logging is not enabled.
AWS-0078 (LOW): Instance Performance Insights enctyption does not use a customer-managed KMS key.
AWS-0089 (LOW): Bucket has logging disabled
AWS-0098 (LOW): Secret explicitly uses the default key.
AWS-0176 (MEDIUM): Instance does not have IAM Authentication enabled
AWS-0177 (MEDIUM): Instance does not have Deletion Protection enabled
```

</details>
