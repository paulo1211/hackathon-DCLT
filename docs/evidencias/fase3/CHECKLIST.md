# Fase 3 - conferência manual

O `make verify-fase3` cobre Terraform, pipelines e manifestos sem usar a AWS, e o `make verify-fase3-aws`
confere o ambiente no ar. Os itens abaixo precisam de alguém olhando ou de captura de tela.

## Antes de tudo

- [ ] `make verify-fase3` sem falhas
- [ ] `make verify-fase3-aws` sem falhas, com o ambiente no ar

## Revisão

- [ ] O grupo concorda com as ADRs 0006 (conta própria e modo Academy), 0010 (endpoint do EKS),
      0011 (pipeline) e 0012 (GitOps e segredos)
- [ ] Orçamento e e-mails de alerta definidos no `terraform.tfvars`

## Capturas para o relatório e o vídeo

- [ ] `terraform plan` e o fim do `terraform apply` (contagem de recursos)
- [ ] Consulta de recursos pela tag `Project=SolidaryTech`
- [ ] Execução de uma pipeline de serviço com todos os estágios verdes
- [ ] Aba Security do GitHub com os relatórios SARIF
- [ ] Pull request bloqueado por segredo ou vulnerabilidade (dá para abrir um PR de teste com uma chave falsa)
- [ ] Comentário do `terraform plan` num pull request
- [ ] Commit `deploy(<serviço>)` feito pela pipeline
- [ ] ArgoCD com as quatro Applications Synced e Healthy
- [ ] `make aws-smoke` passando pelo ALB
- [ ] Orçamento criado no AWS Budgets
