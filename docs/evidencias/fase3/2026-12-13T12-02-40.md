# Verificação - Fase 3: IaC, CI/CD, DevSecOps e GitOps

- **Executado em:** 13/12/2026 12:02:40 (66s)
- **Commit:** `c0b8dc4 + alterações não commitadas`
- **Resultado:** 141/141 aprovados, 0 falhas, 0 avisos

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
| ok | GitOps | [GitOps (ArgoCD)] migrações como hook de Sync antes do Deployment |  |
| ok | Segredos | [GitOps (ArgoCD)] nenhum Secret nos manifestos de produção |  |
| ok | GitOps | [GitOps (ArgoCD)] Namespace de produção fica com o Terraform |  |
| ok | GitOps | [GitOps (ArgoCD)] donation-service: recursos AWS do ConfigMap aws-resources |  |
| ok | GitOps | [GitOps (ArgoCD)] donation-service: NetworkPolicy libera o agente da Pod Identity |  |
| ok | GitOps | [GitOps (ArgoCD)] volunteer-service: recursos AWS do ConfigMap aws-resources |  |
| ok | GitOps | [GitOps (ArgoCD)] volunteer-service: NetworkPolicy libera o agente da Pod Identity |  |
| ok | GitOps | [GitOps (ArgoCD)] imagens de produção apontam para o ECR | 788795537852.dkr.ecr.us-east-1.amazonaws.com/solidarytech/ngo-service:423a2bbc86f14a78158493025e8ceab636d36c25, 788795537852.dkr.ecr.us-east-1.amazonaws.com/solidarytech/donation-service:423a2bbc86f14a78158493025e8ceab636d36c25, 788795537852.dkr.ecr.us-east-1.amazonaws.com/solidarytech/volunteer-service:423a2bbc86f14a78158493025e8ceab636d36c25 |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform fmt |  |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform validate bootstrap | Success! The configuration is valid. |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform validate envs/primary | Success! The configuration is valid. |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] terraform validate envs/dr | Success! The configuration is valid. |
| ok | Terraform | [Terraform: fmt, validate, TFLint e Trivy] TFLint (regras recommended e AWS) |  |
| ok | IaC | [Terraform: fmt, validate, TFLint e Trivy] Trivy: nenhum achado HIGH/CRITICAL no Terraform | ──────────────────┼────────────────────────┼───────────────────┤
│ modules/rds/main.tf              │       terraform        │         0         │
└──────────────────────────────────┴────────────────────────┴───────────────────┘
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
| ok | Segredos | [Pipelines e DevSecOps] Gitleaks: nenhum segredo no histórico do Git | [90m3:03PM[0m [32mINF[0m [1mno leaks found[0m |
| ok | SAST | [Pipelines e DevSecOps] golangci-lint (com gosec) no donation-service | 0 issues. |
| ok | SAST | [Pipelines e DevSecOps] Bandit nos serviços Python (severidade média ou maior) |  |
| ok | Segredos | [Bloqueios do CI com exemplos plantados] Gitleaks barra uma chave AWS plantada |  |
| ok | IaC | [Bloqueios do CI com exemplos plantados] Trivy barra bucket público e SSH aberto plantados |  |
| ok | GitHub | [GitHub] última execução de Dependabot Updates na main | success em 423a2bb |
| ok | GitHub | [GitHub] última execução de donation-service na main | success em 423a2bb |
| ok | GitHub | [GitHub] última execução de manifests na main | success em c0b8dc4 |
| ok | GitHub | [GitHub] última execução de ngo-service na main | success em 423a2bb |
| ok | GitHub | [GitHub] última execução de security na main | success em c0b8dc4 |
| ok | GitHub | [GitHub] última execução de terraform na main | success em 8238b90 |
| ok | GitHub | [GitHub] última execução de volunteer-service na main | success em 423a2bb |
| ok | AWS | [AWS (primary)] credenciais válidas | assumed-role/voclabs |
| ok | AWS | [AWS (primary)] conta 788795537852 está em allowed_account_ids |  |
| ok | Terraform | [AWS (primary)] state do ambiente acessível | om/788795537852/solidary-donations-dlq"
  },
  "sqs_queue_url": {
    "sensitive": false,
    "type": "string",
    "value": "https://sqs.us-east-1.amazonaws.com/788795537852/solidary-donations"
  }
} |
| ok | Terraform | [AWS (primary)] sem drift: plan não encontra mudanças |  |
| ok | Tags | [AWS (primary)] 48 recursos com Project=SolidaryTech |  |
| ok | Tags | [AWS (primary)] todos com Environment=Production e CostCenter=NGO-Core |  |
| ok | EKS | [AWS (primary)] kubeconfig do cluster | Added new context arn:aws:eks:us-east-1:788795537852:cluster/solidarytech-primary to /tmp/verify-fase3-4pcj9w1x/kubeconfig |
| ok | EKS | [AWS (primary)] 2 nós prontos em 2 zonas |  |
| ok | ArgoCD | [AWS (primary)] donation-service: Synced e Healthy | Synced/Healthy |
| ok | ArgoCD | [AWS (primary)] ngo-service: Synced e Healthy | Synced/Healthy |
| ok | ArgoCD | [AWS (primary)] platform: Synced e Healthy | Synced/Healthy |
| ok | ArgoCD | [AWS (primary)] root: Synced e Healthy | Synced/Healthy |
| ok | ArgoCD | [AWS (primary)] volunteer-service: Synced e Healthy | Synced/Healthy |
| ok | Deploy | [AWS (primary)] pods rodando imagens do ECR com a tag do commit | 788795537852.dkr.ecr.us-east-1.amazonaws.com/solidarytech/donation-service:423a2bbc86f14a78158493025e8ceab636d36c25, 788795537852.dkr.ecr.us-east-1.amazonaws.com/solidarytech/ngo-service:423a2bbc86f14a78158493025e8ceab636d36c25, 788795537852.dkr.ecr.us-east-1.amazonaws.com/solidarytech/volunteer-service:423a2bbc86f14a78158493025e8ceab636d36c25 |
| ok | Deploy | [AWS (primary)] ALB criado pelo Ingress | k8s-solidary-solidary-42ff4892d7-1671727367.us-east-1.elb.amazonaws.com |
| ok | Deploy | [AWS (primary)] fluxo completo pelo ALB (ONG, doação idempotente, voluntário) | smoke test concluído (ngo_id=5) |
| ok | SQS | [AWS (primary)] eventos de doação chegaram à fila |  |
| ok | SQS | [AWS (primary)] redrive para a DLQ configurado |  |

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
AWS-0090 (MEDIUM): Bucket does not have versioning enabled
AWS-0094 (LOW): Bucket does not have a corresponding public access block.
AWS-0098 (LOW): Secret explicitly uses the default key.
AWS-0176 (MEDIUM): Instance does not have IAM Authentication enabled
AWS-0177 (MEDIUM): Instance does not have Deletion Protection enabled
AWS-0178 (MEDIUM): VPC does not have VPC Flow Logs enabled.
```

</details>

<details><summary>terraform plan</summary>

```text
module.stack.module.rds.aws_db_subnet_group.this: Refreshing state... [id=solidarytech-primary]
module.stack.module.eks.aws_eks_cluster.this: Refreshing state... [id=solidarytech-primary]
module.stack.module.networking.aws_route_table_association.public["us-east-1b"]: Refreshing state... [id=rtbassoc-0d0b4b3e2cf692e71]
module.stack.module.networking.aws_route_table_association.public["us-east-1a"]: Refreshing state... [id=rtbassoc-0d6c6740b4d37502d]
module.stack.module.networking.aws_nat_gateway.this["us-east-1a"]: Refreshing state... [id=nat-05176fed6c1d58d7e]
module.stack.module.networking.aws_route.private_nat["us-east-1b"]: Refreshing state... [id=r-rtb-0f09c6d3d5db211131080289494]
module.stack.module.networking.aws_route.private_nat["us-east-1a"]: Refreshing state... [id=r-rtb-00145a12bc7a288751080289494]
module.stack.module.rds.aws_db_instance.this: Refreshing state... [id=db-RQXNK73UFSMCK2DFNQM5B6TMX4]
module.stack.module.rds.aws_vpc_security_group_ingress_rule.postgres["eks-cluster"]: Refreshing state... [id=sgr-072891de1067c0f0a]
module.stack.module.eks.aws_eks_access_entry.admin["arn:aws:iam::788795537852:role/voclabs"]: Refreshing state... [id=solidarytech-primary:arn:aws:iam::788795537852:role/voclabs]
module.stack.module.eks.aws_eks_node_group.default: Refreshing state... [id=solidarytech-primary:default]
module.stack.module.rds.aws_secretsmanager_secret_version.master: Refreshing state... [id=arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/master-WMzBfy|terraform-6dq5eFyIzAT9yPsSxgYsZZBhLW]
module.stack.module.eks.aws_eks_addon.this["metrics-server"]: Refreshing state... [id=solidarytech-primary:metrics-server]
module.stack.module.eks.aws_eks_addon.this["vpc-cni"]: Refreshing state... [id=solidarytech-primary:vpc-cni]
module.stack.module.eks.aws_eks_addon.this["coredns"]: Refreshing state... [id=solidarytech-primary:coredns]
module.stack.module.eks.aws_eks_addon.this["kube-proxy"]: Refreshing state... [id=solidarytech-primary:kube-proxy]
module.stack.module.eks.aws_eks_addon.this["eks-pod-identity-agent"]: Refreshing state... [id=solidarytech-primary:eks-pod-identity-agent]
module.stack.module.eks.aws_eks_access_policy_association.admin["arn:aws:iam::788795537852:role/voclabs"]: Refreshing state... [id=solidarytech-primary#arn:aws:iam::788795537852:role/voclabs#arn:aws:eks::aws:cluster-access-policy/AmazonEKSClusterAdminPolicy]
module.stack.module.app_config.random_password.db["donation-service"]: Refreshing state... [id=none]
module.stack.module.app_config.aws_secretsmanager_secret.db["ngo-service"]: Refreshing state... [id=arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/ngo-service/database-url-HE9AGp]
module.stack.module.app_config.aws_secretsmanager_secret.db["donation-service"]: Refreshing state... [id=arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/donation-service/database-url-9Ohehv]
module.stack.module.app_config.kubernetes_namespace_v1.bootstrap: Refreshing state... [id=solidarytech-db-bootstrap]
module.stack.module.app_config.kubernetes_namespace_v1.app: Refreshing state... [id=solidarytech]
module.stack.module.app_config.random_password.db["ngo-service"]: Refreshing state... [id=none]
module.stack.module.alb_controller.helm_release.this: Refreshing state... [id=aws-load-balancer-controller]
module.stack.module.app_config.aws_secretsmanager_secret_version.db["donation-service"]: Refreshing state... [id=arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/donation-service/database-url-9Ohehv|terraform-CCBRmQvDtOANdUyzP3ebavZRf7]
module.stack.module.app_config.aws_secretsmanager_secret_version.db["ngo-service"]: Refreshing state... [id=arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/ngo-service/database-url-HE9AGp|terraform-N4cVj82AsniKLgUNzGt4rQ6EpX]
module.stack.module.app_config.kubernetes_config_map_v1.aws: Refreshing state... [id=solidarytech/aws-resources]
module.stack.module.app_config.kubernetes_config_map_v1.bootstrap: Refreshing state... [id=solidarytech-db-bootstrap/db-bootstrap]
module.stack.module.app_config.kubernetes_secret_v1.db["ngo-service"]: Refreshing state... [id=solidarytech/ngo-service-db]
module.stack.module.app_config.kubernetes_secret_v1.bootstrap: Refreshing state... [id=solidarytech-db-bootstrap/db-bootstrap]
module.stack.module.app_config.kubernetes_secret_v1.db["donation-service"]: Refreshing state... [id=solidarytech/donation-service-db]
module.stack.module.app_config.kubernetes_job_v1.bootstrap: Refreshing state... [id=solidarytech-db-bootstrap/db-bootstrap-8ca975d4]
module.stack.module.argocd.helm_release.argocd: Refreshing state... [id=argocd]
module.stack.module.argocd.helm_release.apps: Refreshing state... [id=argocd-apps]

No changes. Your infrastructure matches the configuration.

Terraform has compared your real infrastructure against your configuration
and found no differences, so no changes are needed.
```

</details>

<details><summary>Recursos por tag Project=SolidaryTech</summary>

```text
arn:aws:dynamodb:us-east-1:788795537852:table/SolidaryTechVolunteers
arn:aws:ec2:us-east-1:788795537852:elastic-ip/eipalloc-07700708e743c86e5
arn:aws:ec2:us-east-1:788795537852:instance/i-012948ead177519de
arn:aws:ec2:us-east-1:788795537852:instance/i-06d39cd272ef8047b
arn:aws:ec2:us-east-1:788795537852:internet-gateway/igw-08868864053db4898
arn:aws:ec2:us-east-1:788795537852:launch-template/lt-055e48eb2140c9302
arn:aws:ec2:us-east-1:788795537852:natgateway/nat-05176fed6c1d58d7e
arn:aws:ec2:us-east-1:788795537852:network-interface/eni-06a169225b37a7a74
arn:aws:ec2:us-east-1:788795537852:network-interface/eni-0ca543f7ff34fcdcc
arn:aws:ec2:us-east-1:788795537852:route-table/rtb-00145a12bc7a28875
arn:aws:ec2:us-east-1:788795537852:route-table/rtb-032c8d8d6e1368501
arn:aws:ec2:us-east-1:788795537852:route-table/rtb-0f09c6d3d5db21113
arn:aws:ec2:us-east-1:788795537852:security-group-rule/sgr-072891de1067c0f0a
arn:aws:ec2:us-east-1:788795537852:security-group/sg-02867289cd2f97618
arn:aws:ec2:us-east-1:788795537852:security-group/sg-07d4244678b13c7a1
arn:aws:ec2:us-east-1:788795537852:subnet/subnet-0219e1c3fa847ba9c
arn:aws:ec2:us-east-1:788795537852:subnet/subnet-0782e804be93ec05c
arn:aws:ec2:us-east-1:788795537852:subnet/subnet-09da51bbb9e3fbb55
arn:aws:ec2:us-east-1:788795537852:subnet/subnet-0d07b4dea0cc387f8
arn:aws:ec2:us-east-1:788795537852:volume/vol-07c512183de5a53f7
arn:aws:ec2:us-east-1:788795537852:volume/vol-0d92627a6b26b19f5
arn:aws:ec2:us-east-1:788795537852:vpc-endpoint/vpce-00fe79b912c507caa
arn:aws:ec2:us-east-1:788795537852:vpc-endpoint/vpce-0c7e96708e44cf98f
arn:aws:ec2:us-east-1:788795537852:vpc/vpc-0d652ca581736aef6
arn:aws:ecr:us-east-1:788795537852:repository/solidarytech/donation-service
arn:aws:ecr:us-east-1:788795537852:repository/solidarytech/ngo-service
arn:aws:ecr:us-east-1:788795537852:repository/solidarytech/volunteer-service
arn:aws:eks:us-east-1:788795537852:access-entry/solidarytech-primary/role/788795537852/voclabs/40d137c6-2cbf-66de-f8d5-f0bf3b4fdce9
arn:aws:eks:us-east-1:788795537852:addon/solidarytech-primary/coredns/72d137c7-1a5a-ef89-6389-2487d42f190d
arn:aws:eks:us-east-1:788795537852:addon/solidarytech-primary/eks-pod-identity-agent/d8d137c7-1a5b-0b8c-9949-db3626e6b169
arn:aws:eks:us-east-1:788795537852:addon/solidarytech-primary/kube-proxy/ecd137c7-1a5e-5acd-6d91-fa849c09b5c3
arn:aws:eks:us-east-1:788795537852:addon/solidarytech-primary/metrics-server/c8d137c7-1a59-94b4-a916-00b3222c04b8
arn:aws:eks:us-east-1:788795537852:addon/solidarytech-primary/vpc-cni/16d137c7-1a5c-a464-be32-05a1eaf86389
arn:aws:eks:us-east-1:788795537852:cluster/solidarytech-primary
arn:aws:eks:us-east-1:788795537852:nodegroup/solidarytech-primary/default/1cd137c6-2cc3-c132-3bcd-97c46913d0ef
arn:aws:kms:us-east-1:788795537852:key/0cc89ec4-1ace-4165-8367-477a0fe6c27d
arn:aws:kms:us-east-1:788795537852:key/8647a0f9-682f-47c9-a52a-4b118c49b6f3
arn:aws:logs:us-east-1:788795537852:log-group:/aws/eks/solidarytech-primary/cluster
arn:aws:rds:us-east-1:788795537852:db:solidarytech-primary
arn:aws:rds:us-east-1:788795537852:pg:solidarytech-primary-f5a6456885246f6aa3ebce61b7
arn:aws:rds:us-east-1:788795537852:snapshot:rds:solidarytech-primary-2026-12-13-13-14
arn:aws:rds:us-east-1:788795537852:subgrp:solidarytech-primary
arn:aws:s3:::solidarytech-tfstate-788795537852
arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/donation-service/database-url-9Ohehv
arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/master-WMzBfy
arn:aws:secretsmanager:us-east-1:788795537852:secret:solidarytech-primary/ngo-service/database-url-HE9AGp
arn:aws:sqs:us-east-1:788795537852:solidary-donations
arn:aws:sqs:us-east-1:788795537852:solidary-donations-dlq
```

</details>

<details><summary>ArgoCD</summary>

```text
NAME                SYNC STATUS   HEALTH STATUS
donation-service    Synced        Healthy
ngo-service         Synced        Healthy
platform            Synced        Healthy
root                Synced        Healthy
volunteer-service   Synced        Healthy
```

</details>

<details><summary>Pods</summary>

```text
NAME                                 READY   STATUS      RESTARTS   AGE     IP             NODE                           NOMINATED NODE   READINESS GATES
donation-service-df647c44f-4n9c8     1/1     Running     0          5m4s    10.20.30.15    ip-10-20-28-245.ec2.internal   <none>           <none>
donation-service-df647c44f-c7zq9     1/1     Running     0          5m4s    10.20.35.249   ip-10-20-39-182.ec2.internal   <none>           <none>
donation-service-migrate-v9xc4       0/1     Completed   0          5m15s   10.20.39.147   ip-10-20-39-182.ec2.internal   <none>           <none>
ngo-service-6bf9d68c55-m56fc         1/1     Running     0          51m     10.20.42.241   ip-10-20-39-182.ec2.internal   <none>           <none>
ngo-service-6bf9d68c55-nsnrm         1/1     Running     0          51m     10.20.18.19    ip-10-20-28-245.ec2.internal   <none>           <none>
ngo-service-migrate-ww5hc            0/1     Completed   0          51m     10.20.26.40    ip-10-20-28-245.ec2.internal   <none>           <none>
volunteer-service-5469b9fc9f-7q9wd   1/1     Running     0          18m     10.20.23.14    ip-10-20-28-245.ec2.internal   <none>           <none>
volunteer-service-5469b9fc9f-jhtlm   1/1     Running     0          17m     10.20.33.44    ip-10-20-39-182.ec2.internal   <none>           <none>
```

</details>

<details><summary>Smoke test pelo ALB</summary>

```text
ok  cria ONG
ok  cria doação
ok  repete a doação com a mesma chave
ok  inscreve voluntário
ok  lista voluntários da ONG
ok  lista doações
smoke test concluído (ngo_id=5)
```

</details>
