# Validação manual do ambiente local

Roteiro para subir o ambiente e conferir o comportamento com os próprios olhos. A verificação automática
(`make verify-fase2`) cobre os mesmos pontos.

## 1. Compose

```bash
make compose-up          # primeira vez leva alguns minutos por causa do build
make compose-ps          # postgres, moto e os três serviços "healthy"; as migrações "Exited (0)"
make smoke               # todas as linhas com "ok"
```

Fluxo de uma doação:

```bash
curl -s localhost:8081/ngos                       # três ONGs de exemplo
curl -si -XPOST localhost:8082/donations -H 'Idempotency-Key: teste-1' \
     -d '{"ngo_id":1,"amount":50,"donor_name":"Maria"}'   # 201 Created
# repita o mesmo comando: 200 e header Idempotent-Replayed: true, sem nova doação
make sqs                                          # o evento DonationCreated com event_id e donation_id
```

Validação dos dados:

```bash
curl -si -XPOST localhost:8082/donations -d '{"ngo_id":1,"amount":-5,"donor_name":"x"}'   # 400
curl -si -XPOST localhost:8083/volunteers -H 'Content-Type: application/json' \
     -d '{"name":"Ana","email":"ana@mail.com","ngo_id":"abc"}'                           # 400
```

Resiliência (o moto guarda a fila em memória, por isso o teste usa `pause` e não `stop`):

```bash
podman pause hackathon-dclt_moto_1       # com docker compose: docker pause <projeto>-moto-1
curl -s -XPOST localhost:8082/donations -d '{"ngo_id":1,"amount":10,"donor_name":"Teste"}'   # continua 201
make compose-logs S=donation-service     # "falha ao publicar evento; nova tentativa agendada"
podman unpause hackathon-dclt_moto_1
make sqs                                  # o evento chega depois que a fila volta
```

O evento pode aparecer duas vezes com o mesmo `event_id`: a primeira tentativa ficou presa durante a pausa e
foi entregue junto com a nova tentativa. É a entrega at-least-once descrita na
[ADR 0002](arquitetura/adr/0002-transactional-outbox-sqs.md), e o consumidor descarta a repetição pelo
`event_id`.

Para encerrar e apagar os dados: `make compose-down`.

## 2. Cluster Kubernetes local (kind)

```bash
make kind-up                 # cerca de 1 a 2 minutos
kubectl -n solidarytech get pods -o wide     # 2 réplicas de cada serviço, uma em cada worker
kubectl -n solidarytech get hpa              # a coluna TARGETS mostra a CPU depois de ~1 minuto
```

Em outro terminal, `make kind-forward` expõe os serviços nas portas 8081 a 8083. Com isso, `make smoke` e
os `curl` da seção anterior funcionam igual ao compose.

Pod Security Admission:

```bash
kubectl -n solidarytech run teste --image=busybox --overrides='{"spec":{"containers":[{"name":"teste","image":"busybox","securityContext":{"privileged":true}}]}}'
# recusado: violates PodSecurity "restricted"
```

Rolling update sem queda (com o `make kind-forward` rodando):

```bash
kubectl -n solidarytech rollout restart deploy/donation-service
kubectl -n solidarytech rollout status deploy/donation-service
```

Para apagar o cluster: `make kind-down`.
