# Verificação - Fase 2: Containers e Kubernetes

- **Executado em:** 12/12/2026 19:57:11 (262s)
- **Commit:** `97b3c49 + alterações não commitadas`
- **Resultado:** 107/107 aprovados, 0 falhas, 0 avisos

| Resultado | Área | Verificação | Detalhe |
|---|---|---|---|
| ok | Ambiente | [Pré-requisitos] Docker ou Podman disponível | podman |
| ok | Ambiente | [Pré-requisitos] kubectl disponível |  |
| ok | Ambiente | [Pré-requisitos] Go disponível (kind e kubeconform via go run) |  |
| ok | Imagens | [Dockerfiles] ngo-service: Dockerfile e .dockerignore |  |
| ok | Imagens | [Dockerfiles] ngo-service: build multi-stage | docker.io/library/python:3.13-slim-trixie -> docker.io/library/python:3.13-slim-trixie |
| ok | Imagens | [Dockerfiles] ngo-service: imagens base com versão fixa (sem latest) |  |
| ok | Imagens | [Dockerfiles] ngo-service: roda como usuário sem privilégios | 10001:10001 |
| ok | Imagens | [Dockerfiles] ngo-service: .dockerignore deixa testes e .env fora da imagem |  |
| ok | Imagens | [Dockerfiles] donation-service: Dockerfile e .dockerignore |  |
| ok | Imagens | [Dockerfiles] donation-service: build multi-stage | docker.io/library/golang:1.26-alpine -> gcr.io/distroless/static-debian13:nonroot |
| ok | Imagens | [Dockerfiles] donation-service: imagens base com versão fixa (sem latest) |  |
| ok | Imagens | [Dockerfiles] donation-service: roda como usuário sem privilégios | 65532:65532 |
| ok | Imagens | [Dockerfiles] donation-service: .dockerignore deixa testes e .env fora da imagem |  |
| ok | Imagens | [Dockerfiles] volunteer-service: Dockerfile e .dockerignore |  |
| ok | Imagens | [Dockerfiles] volunteer-service: build multi-stage | docker.io/library/python:3.13-slim-trixie -> docker.io/library/python:3.13-slim-trixie |
| ok | Imagens | [Dockerfiles] volunteer-service: imagens base com versão fixa (sem latest) |  |
| ok | Imagens | [Dockerfiles] volunteer-service: roda como usuário sem privilégios | 10001:10001 |
| ok | Imagens | [Dockerfiles] volunteer-service: .dockerignore deixa testes e .env fora da imagem |  |
| ok | Imagens | [Dockerfiles] donation-service: imagem final distroless (sem shell) | gcr.io/distroless/static-debian13:nonroot |
| ok | Compose | [Ambiente local (compose)] compose.yaml presente |  |
| ok | Compose | [Ambiente local (compose)] PostgreSQL, emulador AWS, migrações e os três serviços | aws-init, donation-migrate, donation-service, moto, ngo-migrate, ngo-service, postgres, volunteer-service |
| ok | Compose | [Ambiente local (compose)] Healthcheck em todos os serviços de longa duração |  |
| ok | Compose | [Ambiente local (compose)] Serviços esperam as dependências (depends_on com condição) |  |
| ok | Compose | [Ambiente local (compose)] Serviços com sistema de arquivos somente leitura e sem capabilities |  |
| ok | Compose | [Ambiente local (compose)] Script de smoke test |  |
| ok | Manifestos | [Manifestos Kubernetes] Overlays local e production para cada app | 8 overlays |
| ok | Manifestos | [Manifestos Kubernetes] kustomize build de todos os overlays |  |
| ok | Manifestos | [Manifestos Kubernetes] kubeconform (schema estrito, Kubernetes 1.34) | Summary: 64 resources found parsing stdin - Valid: 64, Invalid: 0, Errors: 0, Skipped: 0 |
| ok | Manifestos | [Manifestos Kubernetes] ngo-service: Deployment no overlay production |  |
| ok | Probes | [Manifestos Kubernetes] ngo-service: startup, liveness (/health/live) e readiness (/health/ready) | {'startupProbe': '/health/live', 'livenessProbe': '/health/live', 'readinessProbe': '/health/ready'} |
| ok | Recursos | [Manifestos Kubernetes] ngo-service: requests e limits de CPU e memória | requests {'cpu': '100m', 'memory': '192Mi'} limits {'cpu': '500m', 'memory': '384Mi'} |
| ok | Segurança | [Manifestos Kubernetes] ngo-service: runAsNonRoot, seccomp RuntimeDefault, sem token da API |  |
| ok | Segurança | [Manifestos Kubernetes] ngo-service: root somente leitura, sem escalada de privilégio, capabilities removidas |  |
| ok | Disponibilidade | [Manifestos Kubernetes] ngo-service: RollingUpdate sem indisponibilidade (maxUnavailable 0) |  |
| ok | Disponibilidade | [Manifestos Kubernetes] ngo-service: pods espalhados por zona e por nó |  |
| ok | Disponibilidade | [Manifestos Kubernetes] ngo-service: preStop e terminationGracePeriodSeconds para o graceful shutdown | grace 35s |
| ok | Escalabilidade | [Manifestos Kubernetes] ngo-service: HPA por CPU com no mínimo 2 réplicas | 2-5 |
| ok | Disponibilidade | [Manifestos Kubernetes] ngo-service: PodDisruptionBudget |  |
| ok | Rede | [Manifestos Kubernetes] ngo-service: NetworkPolicy de entrada e saída |  |
| ok | Manifestos | [Manifestos Kubernetes] ngo-service: Service ClusterIP na porta 80 |  |
| ok | Manifestos | [Manifestos Kubernetes] ngo-service: imagem de produção no ECR | ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/solidarytech/ngo-service:latest |
| ok | Segurança | [Manifestos Kubernetes] ngo-service: nenhum Secret versionado no overlay production |  |
| ok | Migrações | [Manifestos Kubernetes] ngo-service: Job de migração como hook PreSync do ArgoCD |  |
| ok | Manifestos | [Manifestos Kubernetes] donation-service: Deployment no overlay production |  |
| ok | Probes | [Manifestos Kubernetes] donation-service: startup, liveness (/health/live) e readiness (/health/ready) | {'startupProbe': '/health/live', 'livenessProbe': '/health/live', 'readinessProbe': '/health/ready'} |
| ok | Recursos | [Manifestos Kubernetes] donation-service: requests e limits de CPU e memória | requests {'cpu': '50m', 'memory': '64Mi'} limits {'cpu': '500m', 'memory': '128Mi'} |
| ok | Segurança | [Manifestos Kubernetes] donation-service: runAsNonRoot, seccomp RuntimeDefault, sem token da API |  |
| ok | Segurança | [Manifestos Kubernetes] donation-service: root somente leitura, sem escalada de privilégio, capabilities removidas |  |
| ok | Disponibilidade | [Manifestos Kubernetes] donation-service: RollingUpdate sem indisponibilidade (maxUnavailable 0) |  |
| ok | Disponibilidade | [Manifestos Kubernetes] donation-service: pods espalhados por zona e por nó |  |
| ok | Disponibilidade | [Manifestos Kubernetes] donation-service: preStop e terminationGracePeriodSeconds para o graceful shutdown | grace 35s |
| ok | Escalabilidade | [Manifestos Kubernetes] donation-service: HPA por CPU com no mínimo 2 réplicas | 2-10 |
| ok | Disponibilidade | [Manifestos Kubernetes] donation-service: PodDisruptionBudget |  |
| ok | Rede | [Manifestos Kubernetes] donation-service: NetworkPolicy de entrada e saída |  |
| ok | Manifestos | [Manifestos Kubernetes] donation-service: Service ClusterIP na porta 80 |  |
| ok | Manifestos | [Manifestos Kubernetes] donation-service: imagem de produção no ECR | ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/solidarytech/donation-service:latest |
| ok | Segurança | [Manifestos Kubernetes] donation-service: nenhum Secret versionado no overlay production |  |
| ok | Migrações | [Manifestos Kubernetes] donation-service: Job de migração como hook PreSync do ArgoCD |  |
| ok | Manifestos | [Manifestos Kubernetes] volunteer-service: Deployment no overlay production |  |
| ok | Probes | [Manifestos Kubernetes] volunteer-service: startup, liveness (/health/live) e readiness (/health/ready) | {'startupProbe': '/health/live', 'livenessProbe': '/health/live', 'readinessProbe': '/health/ready'} |
| ok | Recursos | [Manifestos Kubernetes] volunteer-service: requests e limits de CPU e memória | requests {'cpu': '100m', 'memory': '192Mi'} limits {'cpu': '500m', 'memory': '384Mi'} |
| ok | Segurança | [Manifestos Kubernetes] volunteer-service: runAsNonRoot, seccomp RuntimeDefault, sem token da API |  |
| ok | Segurança | [Manifestos Kubernetes] volunteer-service: root somente leitura, sem escalada de privilégio, capabilities removidas |  |
| ok | Disponibilidade | [Manifestos Kubernetes] volunteer-service: RollingUpdate sem indisponibilidade (maxUnavailable 0) |  |
| ok | Disponibilidade | [Manifestos Kubernetes] volunteer-service: pods espalhados por zona e por nó |  |
| ok | Disponibilidade | [Manifestos Kubernetes] volunteer-service: preStop e terminationGracePeriodSeconds para o graceful shutdown | grace 35s |
| ok | Escalabilidade | [Manifestos Kubernetes] volunteer-service: HPA por CPU com no mínimo 2 réplicas | 2-5 |
| ok | Disponibilidade | [Manifestos Kubernetes] volunteer-service: PodDisruptionBudget |  |
| ok | Rede | [Manifestos Kubernetes] volunteer-service: NetworkPolicy de entrada e saída |  |
| ok | Manifestos | [Manifestos Kubernetes] volunteer-service: Service ClusterIP na porta 80 |  |
| ok | Manifestos | [Manifestos Kubernetes] volunteer-service: imagem de produção no ECR | ACCOUNT_ID.dkr.ecr.us-east-1.amazonaws.com/solidarytech/volunteer-service:latest |
| ok | Segurança | [Manifestos Kubernetes] volunteer-service: nenhum Secret versionado no overlay production |  |
| ok | Segurança | [Manifestos Kubernetes] Namespace com Pod Security Admission restricted |  |
| ok | Rede | [Manifestos Kubernetes] NetworkPolicy default-deny no namespace |  |
| ok | Exposição | [Manifestos Kubernetes] Ingress (ALB) com rotas para os três serviços | {'/ngos': 'ngo-service', '/donations': 'donation-service', '/volunteers': 'volunteer-service'} |
| ok | Imagens | [Build e varredura das imagens] ngo-service: build | f59ffd56c878d4c928a3eaaf4fdb04557f80dc62de73de6297a5022d9bf5e792 |
| ok | Imagens | [Build e varredura das imagens] ngo-service: tamanho até 250 MB | 171.7 MB |
| ok | Imagens | [Build e varredura das imagens] ngo-service: usuário da imagem não é root | 10001:10001 |
| ok | Imagens | [Build e varredura das imagens] donation-service: build | 488a800e9eccb3dca001fc96a38a555d5e37d30faf8faaa26844975be7539d71 |
| ok | Imagens | [Build e varredura das imagens] donation-service: tamanho até 30 MB | 17.7 MB |
| ok | Imagens | [Build e varredura das imagens] donation-service: usuário da imagem não é root | 65532:65532 |
| ok | Imagens | [Build e varredura das imagens] volunteer-service: build | 37947a146380a25fd20744b8db04849c0c0a697b35d1257534de4395430a0f64 |
| ok | Imagens | [Build e varredura das imagens] volunteer-service: tamanho até 250 MB | 190.0 MB |
| ok | Imagens | [Build e varredura das imagens] volunteer-service: usuário da imagem não é root | 10001:10001 |
| ok | Segurança | [Build e varredura das imagens] ngo-service: Trivy sem HIGH/CRITICAL com correção disponível | limpo |
| ok | Segurança | [Build e varredura das imagens] donation-service: Trivy sem HIGH/CRITICAL com correção disponível | limpo |
| ok | Segurança | [Build e varredura das imagens] volunteer-service: Trivy sem HIGH/CRITICAL com correção disponível | limpo |
| ok | Compose | [Ambiente local com compose] Ferramenta de compose disponível |  |
| ok | Compose | [Ambiente local com compose] Portas 8081-8083 livres |  |
| ok | Compose | [Ambiente local com compose] compose up |  |
| ok | Compose | [Ambiente local com compose] Os três serviços ficam prontos (/health/ready) |  |
| ok | Compose | [Ambiente local com compose] Smoke test: ONG, doação idempotente e voluntário | smoke test concluído (ngo_id=3) |
| ok | Compose | [Ambiente local com compose] Evento DonationCreated chega na fila SQS do emulador | ['DonationCreated'] |
| ok | Compose | [Ambiente local com compose] Contêineres dos serviços com root somente leitura | true true true |
| ok | Kubernetes | [Deploy num cluster kind] Cluster kind criado e overlay local aplicado (scripts/kind-up.sh) |  |
| ok | Kubernetes | [Deploy num cluster kind] Pods dos três serviços Running e Ready | 6/6 prontos |
| ok | Migrações | [Deploy num cluster kind] Jobs de migração concluídos |  |
| ok | Kubernetes | [Deploy num cluster kind] Nenhum restart de contêiner | 0 restarts |
| ok | Disponibilidade | [Deploy num cluster kind] Réplicas de cada serviço em duas zonas | donation-service: ['us-east-1a', 'us-east-1b'], ngo-service: ['us-east-1a', 'us-east-1b'], volunteer-service: ['us-east-1a', 'us-east-1b'] |
| ok | Segurança | [Deploy num cluster kind] Pod Security Admission recusa pod privilegiado | Error from server (Forbidden): error when creating "STDIN": pods "privilegiado" is forbidden: violates PodSecurity "restricted:latest": privileged (container "x |
| ok | Rede | [Deploy num cluster kind] ngo-service alcança o PostgreSQL |  |
| ok | Rede | [Deploy num cluster kind] NetworkPolicy bloqueia ngo-service -> donation-service |  |
| ok | Rede | [Deploy num cluster kind] NetworkPolicy bloqueia saída para a internet |  |
| ok | Kubernetes | [Deploy num cluster kind] Smoke test pelo Service de cada app | smoke test concluído (ngo_id=3) |
| ok | Escalabilidade | [Deploy num cluster kind] HPA recebe métricas de CPU (metrics-server) |  |
| ok | Escalabilidade | [Deploy num cluster kind] HPA aumenta as réplicas do donation-service sob carga | donation-service    Deployment/donation-service    cpu: 875%/70%   2         10        2          61s |
| ok | Disponibilidade | [Deploy num cluster kind] Rolling update do donation-service sem nenhuma requisição com erro | 5229 ok, 0 erros |

## Saídas das ferramentas

<details><summary>Trivy (docker.io/aquasec/trivy:0.77.0)</summary>

```text
ngo-service: 0 vulnerabilidades HIGH/CRITICAL corrigíveis
donation-service: 0 vulnerabilidades HIGH/CRITICAL corrigíveis
volunteer-service: 0 vulnerabilidades HIGH/CRITICAL corrigíveis
```

</details>

<details><summary>Smoke test no compose</summary>

```text
ok  ready http://localhost:8081
ok  ready http://localhost:8082
ok  ready http://localhost:8083
ok  cria ONG
ok  cria doação
ok  repete a doação com a mesma chave
ok  inscreve voluntário
ok  lista voluntários da ONG
ok  lista doações
smoke test concluído (ngo_id=3)
```

</details>

<details><summary>kind-up.sh</summary>

```text
deployment.apps/moto condition met
deployment.apps/postgres condition met
job.batch/aws-init condition met
job.batch/donation-service-migrate condition met
job.batch/ngo-service-migrate condition met
deployment.apps/donation-service condition met
deployment.apps/ngo-service condition met
deployment.apps/volunteer-service condition met
NAME                                 READY   STATUS      RESTARTS   AGE   IP           NODE                          NOMINATED NODE   READINESS GATES
donation-service-5c96bcf65f-9m2nl    1/1     Running     0          5s    10.244.1.4   solidarytech-verify-worker2   <none>           <none>
donation-service-5c96bcf65f-cv2kc    1/1     Running     0          5s    10.244.2.7   solidarytech-verify-worker    <none>           <none>
donation-service-migrate-vms84       0/1     Completed   0          5s    10.244.1.5   solidarytech-verify-worker2   <none>           <none>
ngo-service-79755d44d-m6fjd          1/1     Running     0          6s    10.244.1.3   solidarytech-verify-worker2   <none>           <none>
ngo-service-79755d44d-nllrk          1/1     Running     0          6s    10.244.2.6   solidarytech-verify-worker    <none>           <none>
ngo-service-migrate-xdvm5            0/1     Completed   0          6s    10.244.2.5   solidarytech-verify-worker    <none>           <none>
volunteer-service-7b4b7b76df-l7zbg   1/1     Running     0          5s    10.244.1.6   solidarytech-verify-worker2   <none>           <none>
volunteer-service-7b4b7b76df-w44sg   1/1     Running     0          5s    10.244.2.8   solidarytech-verify-worker    <none>           <none>
using podman due to KIND_EXPERIMENTAL_PROVIDER
enabling experimental podman provider
Creating cluster "solidarytech-verify" ...
 - Ensuring node image (kindest/node:v1.37.0)   ...
 ok Ensuring node image (kindest/node:v1.37.0) 
 - Preparing nodes      ...
 ok Preparing nodes    
 - Writing configuration   ...
 ok Writing configuration 
 - Starting control-plane   ...
 ok Starting control-plane 
 - Installing CNI   ...
 ok Installing CNI 
 - Installing StorageClass   ...
 ok Installing StorageClass 
 - Joining worker nodes   ...
 ok Joining worker nodes 
Set kubectl context to "kind-solidarytech-verify"
You can now use your cluster with:

kubectl cluster-info --context kind-solidarytech-verify

Have a question, bug, or feature request? Let us know! https://kind.sigs.k8s.io/#community 
Copying blob sha256:54ae9782e24f4abba5eebc5cc388f983b590abb011b69f20e0e592240bb7a698
Copying blob sha256:44c47efe01a11b4195ee9e7ec5f9a2b5d3470b9d598a60e249274490a466289a
Copying blob sha256:4a70c909e606e9b43c928c8e3a4e2597f16851acb82fe02120cd6cf54bc6b79e
Copying blob sha256:38d5992455ab6eb72ae9048fbf38b995a0158315199c3be290c129bd76b6f69d
Copying blob sha256:9898f1b360077a2d066787c87b43cc5173c517a53bab96a31e4f963e4979c379
Copying blob sha256:3285396acb4823f27e997cf460cc092d3156ec2c74c51fc79cf9bda0626578e9
Copying blob sha256:75d5edf7d6f9ba7a396f0d18fbed4a6823f61cb62c9334eba46883dfa86af0da
Copying blob sha256:3c2ac999ee5a92f7f4d80ac64c4b5ea6c909dd2e44dd8ac36862cd76669b2764
Copying config sha256:f59ffd56c878d4c928a3eaaf4fdb04557f80dc62de73de6297a5022d9bf5e792
Writing manifest to image destination
using podman due to KIND_EXPERIMENTAL_PROVIDER
enabling experimental podman provider
Copying blob sha256:a840dc2895e4fad2818f1924cbc18b764eedb5ef8e014ac085b9f70532578c48
Copying blob sha256:621c35e751a51a9a9dc3e80aa0b7fe8be2a93402ea6ccd307d30852cd7776cda
Copying blob sha256:b64fe4bb89ff075efc03878811052cbaf4f9dd891aed968e9ed6993fedf1f4a7
Copying blob sha256:b5764396d8d3f88c6c91b8e97022f147ec721afcf85710d96775922e0df881af
Copying blob sha256:275a30dd8ce958b21daa9ad962c6fbc09f98306ee2f486b65c9075dc257b1412
Copying blob sha256:4d049f83d9cf21d1f5cc0e11deaf36df02790d0e60c1a3829538fb4b61685368
Copying blob sha256:af5aa97ebe6ce1604747ec1e21af7136ded391bcabe4acef882e718a87c86bcc
Copying blob sha256:6f1cdceb6a3146f0ccb986521156bef8a422cdbb0863396f7f751f575ba308f4
Copying blob sha256:bd3cdfae1d3fdd83a2231d608969b38b82349777c2fff9a7c12d54f8ac5c9b38
Copying blob sha256:4cde6b0bb6f50a5f255eef7b2a42162c661cf776b803225dcac9a659e396bb6b
Copying blob sha256:ad51d0769d16ba578106a177987dfe3d2e02c1668c852b795b2f6b024068242a
Copying blob sha256:f0e42608573850bddc6e1dcabb8a6ea34676a336964b3dbf006a4451f448be9f
Copying blob sha256:0762a1f6557d1e88a761ab05aa7f65a10dc0e559913ea13befb873d907e1a396
Copying blob sha256:ef0fe59c4c55bb7e9253885b3abff6e6ce43135e6acbbe5bee235e575550f991
Copying config sha256:488a800e9eccb3dca001fc96a38a555d5e37d30faf8faaa26844975be7539d71
Writing manifest to image destination
using podman due to KIND_EXPERIMENTAL_PROVIDER
enabling experimental podman provider
Copying blob sha256:54ae9782e24f4abba5eebc5cc388f983b590abb011b69f20e0e592240bb7a698
Copying blob sha256:44c47efe01a11b4195ee9e7ec5f9a2b5d3470b9d598a60e249274490a466289a
Copying blob sha256:4a70c909e606e9b43c928c8e3a4e2597f16851acb82fe02120cd6cf54bc6b79e
Copying blob sha256:38d5992455ab6eb72ae9048fbf38b995a0158315199c3be290c129bd76b6f69d
Copying blob sha256:9d3d4d5ab8ad9c574895154979ee46b5c14e744fa314863dfdd2b1b9a8455af5
Copying blob sha256:ee4f3a6aca4178cc67e72c2c8e53886f3aa5b5c2e6a5150da43427a81dac2544
Copying blob sha256:8dc58aa9168bdf0f080d88976abf25416a8d73a9a7bba93d3fbfaad4dae41c80
Copying blob sha256:dd099d46bb0b9720149512cfdc5cc3570e36b90e9a33cc72c578200e324dbf8b
Copying config sha256:37947a146380a25fd20744b8db04849c0c0a697b35d1257534de4395430a0f64
Writing manifest to image destination
using podman due to KIND_EXPERIMENTAL_PROVIDER
enabling experimental podman provider
```

</details>

<details><summary>kubectl get pods -o wide</summary>

```text
NAME                                 READY   STATUS      RESTARTS   AGE   IP           NODE                          NOMINATED NODE   READINESS GATES
donation-service-5c96bcf65f-9m2nl    1/1     Running     0          6s    10.244.1.4   solidarytech-verify-worker2   <none>           <none>
donation-service-5c96bcf65f-cv2kc    1/1     Running     0          6s    10.244.2.7   solidarytech-verify-worker    <none>           <none>
donation-service-migrate-vms84       0/1     Completed   0          6s    10.244.1.5   solidarytech-verify-worker2   <none>           <none>
ngo-service-79755d44d-m6fjd          1/1     Running     0          7s    10.244.1.3   solidarytech-verify-worker2   <none>           <none>
ngo-service-79755d44d-nllrk          1/1     Running     0          7s    10.244.2.6   solidarytech-verify-worker    <none>           <none>
ngo-service-migrate-xdvm5            0/1     Completed   0          7s    10.244.2.5   solidarytech-verify-worker    <none>           <none>
volunteer-service-7b4b7b76df-l7zbg   1/1     Running     0          6s    10.244.1.6   solidarytech-verify-worker2   <none>           <none>
volunteer-service-7b4b7b76df-w44sg   1/1     Running     0          6s    10.244.2.8   solidarytech-verify-worker    <none>           <none>
```

</details>

<details><summary>HPA sob carga</summary>

```text
NAME                REFERENCE                      TARGETS         MINPODS   MAXPODS   REPLICAS   AGE
donation-service    Deployment/donation-service    cpu: 875%/70%   2         10        2          61s
ngo-service         Deployment/ngo-service         cpu: 1%/70%     2         5         2          62s
volunteer-service   Deployment/volunteer-service   cpu: 2%/70%     2         5         2          61s
```

</details>
