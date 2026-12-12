# Fase 2 - conferência manual

O `make verify-fase2` cobre imagens, compose e o deploy no kind. Os itens abaixo precisam de alguém olhando.

## Antes de tudo

- [ ] `make verify-fase2` terminou sem falhas (ver `ULTIMO.md`)

## Revisão

- [ ] Requests e limits iniciais fazem sentido para o grupo (serão recalibrados na Fase 5)
- [ ] O grupo concorda com as ADRs 0008 (moto no lugar do LocalStack) e 0009 (Kustomize e padrões)
- [ ] O overlay de produção ainda tem `ACCOUNT_ID` e tag `latest` na imagem; a Fase 3 troca pelo ECR real e
      pela tag do commit

## Capturas para o relatório e o vídeo

- [ ] `make compose-up` e `make smoke` no terminal
- [ ] Tamanho das imagens (`docker images` ou `podman images`): donation-service com cerca de 17 MB
- [ ] Resultado do Trivy limpo, do relatório da verificação
- [ ] `kubectl -n solidarytech get pods -o wide` com as réplicas em duas zonas
- [ ] `kubectl -n solidarytech get hpa` antes e durante a carga
- [ ] Pod privilegiado recusado pelo Pod Security Admission
