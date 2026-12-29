# Queda de 1 a 2 minutos a cada deploy

Investigação só de leitura. **Nada foi alterado**: este documento é uma proposta para o dono aprovar.

## Resumo

- **Causa principal (alta certeza):** com build pack *Docker Compose*, o Coolify para **todos** os contêineres antigos antes de subir os novos. Não há *rolling update* para Compose.
- **O que alonga:** `api` e `portal` só fazem o primeiro healthcheck 30 s depois de subir, e o proxy (Traefik) não roteia para contêiner que ainda não está saudável.
- **Por que chega a 2 minutos:** merges próximos geram dois deploys seguidos, ou seja, duas quedas.
- **Recomendação:** opção B (healthcheck rápido + pular deploy repetido). Só muda o repositório; nada no painel do Coolify.

## Onde o tempo é gasto

Medido nos logs de três deploys (Coolify 4.7.13). Exemplo do mais recente, contando do início da remoção:

| Etapa | Duração | Site fora? |
|---|---|---|
| Clone e download das imagens (antes da parada) | ~30 s | não |
| Parada e remoção dos contêineres antigos | ~10 s | sim (a partir da parada da `api` ou do `portal`) |
| Nova checagem das imagens (`pull_policy: always`) e criação dos contêineres | ~6 s | sim |
| `migrar` (a `api` espera ele terminar) | ~8 s | sim |
| `api` sobe até registrar o início do servidor | ~8 s | sim |
| Espera pelo primeiro healthcheck | ~22 s | sim |
| **Total da queda** | **~45 a 55 s** | |

- Nos três deploys medidos, da remoção até a `api` saudável: **~53 a 57 s**.
- O build acontece no GitHub Actions; no servidor não há build.
- A Evolution leva mais ~22 s para ficar saudável, mas isso só atrasa o "finished" do Coolify, não o site.
- O `portal` sobe junto com a `api` e tem o mesmo healthcheck de 30 s.

**Como o healthcheck pesa:** sem `start_period`, o Docker faz a primeira checagem só depois de `interval` (30 s). Teste local: contêiner igual ficou saudável aos ~30 s; com `start_period` + `start_interval: 2s`, em menos de 4 s. O provedor Docker do Traefik 3.8 descarta contêiner que não está `healthy` (salvo com `allowEmptyServices`, que não está ligado).

**Não medido (suposição):** o instante exato dos 503 visto de fora (o proxy não grava log de acesso) e o instante em que os novos contêineres ficaram saudáveis (calculado: subida + 30 s).

## Deploys repetidos e o "cancelado"

- **Fato:** cada merge na `main` roda um `verificar`, e cada `verificar` verde dispara um `deploy`. Três merges em menos de 30 s geraram três disparos.
- **Fato:** o `concurrency` do workflow aceita um rodando e um na fila; o terceiro cancela o que estava na fila. Por isso aparece "cancelado". Não é erro.
- **Fato:** no último lote, o Coolify fez dois deploys em sequência. A `api` do primeiro ficou saudável por cerca de 30 s e caiu de novo. No histórico há vários pares (e alguns trios) para o mesmo commit do Compose.
- **Fato:** o Coolify registra sempre o topo da `main`, mas a imagem `:main` é a do commit que disparou o workflow. No primeiro deploy do lote, o Compose era do commit mais novo e a imagem, do anterior.
- **Risco (suposição, não visto):** se o `verificar` de um commit antigo terminar depois do novo, a imagem antiga pode ser a última publicada. A opção B também cobre isso.

## Há *rolling update*?

Não para Compose. A [documentação do Coolify](https://github.com/coollabsio/coolify-docs/blob/main/content/docs/applications/deployments/rolling-updates.mdx) diz isso, e o código da versão instalada confirma: no caminho Compose, os contêineres antigos são parados antes do `up`, sem condição. Trocar o comando de start pelo painel não evita a parada.

## Opções

| | A. Healthcheck rápido | **B. A + pular deploy repetido** | C. `api` e `portal` em recursos separados com *rolling update* |
|---|---|---|---|
| Ganho esperado (estimativa) | queda de ~55 s para ~35 s | ~35 s, e uma só queda por lote de merges (de ~2 min para ~35 s) | queda perto de zero em `api` e `portal` |
| Esforço | minutos | cerca de 1 h | 1 a 2 dias |
| Risco | baixo | baixo | médio a alto |
| Muda no Coolify (só o dono) | nada | nada | dois recursos novos, mover domínios, variáveis e segredos gerados, rede entre stacks, healthcheck e migração |

Sobre a C: *rolling update* não vale para porta publicada no host nem nome fixo de contêiner; `migrar` passa a ter de rodar antes, e a versão antiga convive com o esquema novo. Só compensa se ~35 s por deploy incomodar de verdade.

## Recomendação: opção B

Depois de aprovada, vira um PR com as duas mudanças abaixo.

### 1. `docker-compose.prod.yml`

Nos serviços `api` e `portal`, acrescentar ao `healthcheck`:

```yaml
      start_period: 60s
      start_interval: 2s
```

`interval`, `timeout` e `retries` continuam iguais. Exige Docker Engine 25+ (o de produção é 29).

### 2. `.github/workflows/deploy.yml`

Novo job antes de `imagem`; o `deploy` já depende de `imagem` e é pulado junto.

```yaml
  atual:
    if: (a mesma condição que hoje está em `imagem`)
    runs-on: ubuntu-latest
    outputs:
      sim: ${{ steps.topo.outputs.sim }}
    steps:
      - id: topo
        env:
          GH_TOKEN: ${{ github.token }}
          SHA: ${{ github.event.workflow_run.head_sha || github.sha }}
        run: |
          topo=$(gh api "repos/$GITHUB_REPOSITORY/commits/main" --jq .sha)
          if [ "$GITHUB_EVENT_NAME" = workflow_dispatch ] || [ "$topo" = "$SHA" ]; then
            echo "sim=true" >> "$GITHUB_OUTPUT"
          else
            echo "sim=false" >> "$GITHUB_OUTPUT"
          fi

  imagem:
    needs: atual
    if: needs.atual.outputs.sim == 'true'
```

**Efeito colateral:** se o commit mais novo falhar no `verificar`, o anterior (verde) não sobe sozinho. Para subi-lo, corrigir a `main` ou disparar o `deploy` à mão (que publica o topo da `main`).

### Como conferir depois do merge

O próprio merge dispara um deploy. Durante ele, de fora da rede:

```sh
while true; do
  printf '%s %s\n' "$(date +%T)" "$(curl -s -o /dev/null -w '%{http_code}' -m 3 https://<dominio-publico>/health)"
  sleep 1
done
```

No servidor, só leitura (o resultado esperado é `2s`, o que prova que o Coolify preservou o campo):

```sh
docker inspect <contêiner-api> --format '{{.Config.Healthcheck.StartInterval}}'
```

### Como voltar atrás

Reverter o PR (`git revert -m 1 <sha-do-merge>`, novo PR, merge). O deploy seguinte recria os contêineres com o healthcheck antigo. Não há migração nem configuração de painel a desfazer. Se o workflow novo impedir o deploy, disparar `deploy` à mão não passa pela checagem de topo.

## Fora do escopo, se ainda for pouco

Restam ~30 s de parada, subida, migração e inicialização. Reduzir abaixo disso, mantendo o Compose, pede medir qual contêiner segura os ~10 s da parada. Zerar pede a opção C.
