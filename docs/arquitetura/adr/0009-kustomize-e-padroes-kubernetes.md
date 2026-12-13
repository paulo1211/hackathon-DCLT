# ADR 0009 - Kustomize e padrões dos manifestos Kubernetes

Status: aceita
Data: 12/12/2026

## Contexto

Os três serviços precisam rodar no EKS com o mesmo nível de segurança e disponibilidade, e também num
cluster local (kind) para testes. A diferença entre os ambientes é pequena: imagem, endereço dos
serviços da AWS e de onde vêm os segredos.

## Decisão

- **Kustomize em vez de Helm.** Cada app tem uma `base` e os overlays `local` e `production`. Como as
  variações são poucas, patches são mais simples de ler e revisar do que templates. O ArgoCD aplica
  Kustomize nativamente.
- **Um namespace `solidarytech` com Pod Security Admission no perfil `restricted`.** Os pods rodam sem
  root, com o sistema de arquivos somente leitura, sem capabilities e com seccomp `RuntimeDefault`. Um
  pod fora desse padrão é recusado pelo próprio cluster.
- **NetworkPolicy com bloqueio por padrão.** Cada serviço libera só a porta da aplicação na entrada, e na
  saída apenas DNS, PostgreSQL (5432) e HTTPS (443) quando usa. Os serviços não conversam entre si.
- **Disponibilidade:**
  - duas réplicas no mínimo, espalhadas por zona;
  - rolling update com `maxUnavailable: 0`;
  - PodDisruptionBudget;
  - `preStop` de 5 segundos, para o pod sair do balanceador antes de receber o SIGTERM.
- **HPA por CPU** (70%), com subida rápida e descida lenta (5 minutos de estabilização).
- **Migrações em Job**, marcado como hook de Sync do ArgoCD na onda -1: a migração roda antes do
  Deployment em cada deploy, e não na subida de cada pod. Não é PreSync porque no primeiro deploy o
  ConfigMap e a ServiceAccount do serviço ainda não existiriam.
- **Um único ALB** (AWS Load Balancer Controller, alvos em modo IP) com as rotas `/ngos`, `/donations` e
  `/volunteers`.

## Consequências

O mesmo manifesto roda no kind e no EKS, e a verificação da Fase 2 confere esses comportamentos num
cluster real:

- pod privilegiado recusado;
- tráfego bloqueado entre serviços;
- HPA escalando sob carga;
- rolling update sem erros.

Os requests e limits de CPU e memória são valores iniciais; eles serão ajustados com dados de carga na
Fase 5. O Secret com a `DATABASE_URL` de produção não fica no Git e passa a ser criado na Fase 3.
