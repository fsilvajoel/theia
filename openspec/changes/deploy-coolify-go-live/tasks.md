# Tasks

Passo a passo e valores em `docs/deploy/checklist-coolify.md`, seção 2. 🧑 = só o dono.

O deploy no ar difere do checklist: ver a nota em `deploy-pipeline-producao/tasks.md`.

## A. Não depende da API publicada

- [x] 1.1 Conferir o mapeamento do Compose para `AUTHENTICATION_API_KEY`, sem divulgar valores
- [x] 1.2 Verificar exclusão do `.env` e ausência de segredos no diff
- [ ] 1.3 Testar no dev que a versão da Evolution aceita `AUTHENTICATION_API_KEY`, sem imprimir o valor
- [ ] 1.4 Testar no dev o roteiro de pareamento por QR (checklist, 2.9)
- [ ] 1.5 Testar os valores padrão das flags (tudo desligado no primeiro deploy)
- [ ] 1.6 🧑 Limpar a base do Supabase (`deploy-migracao-supabase`), desligar a Data API e montar a `DATABASE_URL`
- [ ] 1.7 🧑 Gerar chaves de produção e criar as chaves no OpenRouter e no Groq
- [ ] 1.8 🧑 Criar o environment `production` no GitHub

## B. Publicação (depende de `deploy-pipeline-producao` mesclado)

- [x] 2.1 🧑 Liberar o pacote no GHCR e criar o recurso Docker Compose no Coolify, com variáveis e *Auto Deploy* desligado
  - Evidência: produção no ar com a imagem do GHCR (`docker-compose.prod.yml`).
- [x] 2.2 🧑 Cadastrar `COOLIFY_WEBHOOK` e `COOLIFY_TOKEN` no environment `production`
  - Cadastrados como secrets do repositório (o `deploy.yml` não usa environment `production`); o disparo passa.
- [ ] 2.3 🧑 Criar DNS, certificado e entrada no nginx para o domínio do projeto
- [ ] 2.4 🧑 Rodar `deploy.yml` e acompanhar `migrar` e logs

## C. Depende da API publicada

- [ ] 3.1 🧑 Parear o número dedicado (não pareado no dev)
- [ ] 3.2 Rodar a verificação pós-deploy e o smoke (`deploy-smoke-teste-ambiente`)
- [ ] 3.3 Confirmar heartbeat e alerta do monitor (`deploy-monitor-externo`, com `deploy-heartbeat-worker` e `monitor-checagens-operacionais`)
- [ ] 3.4 Fechar o checklist de go-live com contingência e autorização do dono
- [ ] 3.5 🧑 Ligar o beta (checklist, 2.10) e registrar beta e congelamento
