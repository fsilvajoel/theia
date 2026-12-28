# Tasks

O Compose de produção é o `docker-compose.prod.yml` e o CI de PR é o `verificar.yml`; não há dependência de `deploy-pipeline-producao`.

## A. Não depende da API publicada

- [ ] 1. Adicionar a validação dos dois Compose ao workflow `verificar.yml`, com valores fictícios
- [ ] 2. Confirmar localmente o mesmo comando
- [ ] 3. Teste negativo: o passo falha sem `DATABASE_URL` (produção) e sem `AUTHENTICATION_API_KEY` (dev)
- [ ] 4. Checar `ESPACAMENTO_ENVIOS_SEGUNDOS` no `worker` e ausência de `ports` na saída do `config` de produção
- [ ] 5. PR e merge só com o ok do dono; CI verde

## B. Depende da API publicada

Nada.
