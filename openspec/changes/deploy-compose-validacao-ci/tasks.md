# Tasks

Depende de `deploy-pipeline-producao` (tarefas 2.4 a 3.3).

## A. Não depende da API publicada

- [ ] 1. Adicionar a validação dos dois Compose ao job `static` de `ci.yml` e `deploy.yml`, com valores fictícios
- [ ] 2. Confirmar localmente o mesmo comando
- [ ] 3. Teste negativo: o passo falha sem `AUTHENTICATION_API_KEY` e sem `IMAGE_TAG`
- [ ] 4. Checar `ESPACAMENTO_ENVIOS_SEGUNDOS` no `worker` e ausência de `ports` na saída do `config` de produção
- [ ] 5. PR e merge só com o ok do dono; CI verde

## B. Depende da API publicada

Nada.
