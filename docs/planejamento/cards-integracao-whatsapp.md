# Cards complementares — integração e testes do WhatsApp

_Plano de 11/12/2026. WAI-01 e WAI-02 implementados; WAI-03 pronto para execução manual por operador. O eco permanece restrito ao teste sintético. Não substitui os cards S8–S14, MC ou FL._

## 1. Análise do escopo atual

O caminho pretendido é:

```text
WhatsApp de teste
  -> Evolution API
  -> POST de webhook autenticado
  -> normalização + deduplicação
  -> job durável no Procrastinate
  -> worker / ProcessarEntrada
  -> fluxo registrado
  -> CanalPort
  -> Evolution API
  -> WhatsApp de teste
```

### O que já está planejado

- **S8–S14** em `docs/planejamento/card-esqueleto-arquitetura.md`: adaptador Evolution; API com autenticação, deduplicação e fila; worker; Compose; fumaça real de "oi" e resposta "oi".
- **MC-16/17/21** em `docs/planejamento/cards-motor-conversacao.md`: processamento de entrada, worker chamando o motor e teste ponta a ponta local com Postgres e `FakeCanal`.
- **FL-07/08/14/18/20** em `docs/planejamento/cards-fluxos-conversacao.md`: envio de pergunta, voto, encaminhada, contratos de adaptador e ponta a ponta dos fluxos.
- **OpenSpec 2.1** em `openspec/changes/desafio-ano-novo-2027/tasks.md`: teste real de viabilidade da enquete na Evolution. Este é um ensaio operacional separado, não substitui os testes automatizados.

Esses planos já cobrem grande parte da implementação. Os cards abaixo fecham as lacunas de verificação entre as frentes, sem reimplementar o motor ou os fluxos.

### Estado observado no código existente

- `CanalPort` define envio assíncrono de texto, pergunta com opções e normalização; o fake tem testes de contrato.
- O normalizador da Evolution reconhece texto, áudio e encaminhada com fixtures, mas ainda não reconhece votos de enquete.
- `EvolutionCliente` implementa `CanalPort`; URL e instância são configuráveis por ambiente.
- A rota pública única é `POST /webhook/evolution`, autenticada por `X-API-Key`.
- O webhook guarda apenas os campos normalizados enquanto a mensagem aguarda o worker; o job recebe somente o ID. O texto pendente é apagado após o processamento e, em cada webhook, IDs técnicos com mais de 7 dias são removidos.
- O worker executa um eco mínimo apenas se `ECO_ATIVO=true`, o remetente corresponder a `ECO_DESTINO_TESTE` e o texto inteiro seguir `teste-wa-<nonce>`. Qualquer outra mensagem é descartada sem resposta.
- `tests/integracao/test_api.py` cobre autenticação, JSON inválido, evento ignorado, deduplicação e falha da fila; `tests/integracao/conversa/test_webhook_pipeline.py` cobre webhook→fila→processador→`FakeCanal`.
- O Compose de desenvolvimento publica a Evolution somente em `127.0.0.1:8081`; a callback usa a rede interna Docker.

## 2. Fronteiras: o que estes cards não repetem

- Não redefinem `CanalPort`, o motor, a ordem de roteamento, os estados ou os fluxos.
- Não reimplementam normalização de payload, enquete, voto ou encaminhada; isso permanece em S8 e FL-07/08/14.
- Não substituem `FakeCanal` nem os testes de fluxo MC-21/FL-20.
- Não usam um número real em CI. Testes automatizados usam fixtures sintéticas e transporte HTTP simulado; a fumaça com WhatsApp é manual e restrita a número de teste autorizado.

## 3. Cards

### WAI-01 — Contrato HTTP do webhook e autenticação

**Objetivo:** tornar verificável a borda HTTP que recebe eventos da Evolution. Complementa S10; não cria um segundo webhook.

**Arquivos esperados**
- `src/tehia/apps/api/rotas/webhook_evolution.py`
- `src/tehia/apps/api/composicao.py`
- `src/tehia/settings.py` (somente se o contrato exigir ajuste)
- `tests/integracao/test_api.py`
- `tests/unit/evolution/fixtures/` (fixtures sem identificadores reais)

**Dependências:** S8 e S10. O handler exige `X-API-Key`; a instância Evolution deve configurar esse header customizado. A fonte oficial consultada expõe configuração de headers, mas a imagem `evolution:v2.1.0` ainda precisa confirmar esse envio no smoke manual; `apikey` no JSON não é tratado como header.

**Definition of Ready**
- [x] Caminho público único aprovado: `POST /webhook/evolution`; prefixo do router e caminho não se duplicam.
- [x] Contrato de autenticação e respostas HTTP documentado, incluindo evento desconhecido reconhecido sem retry.
- [x] Fixture de evento sintética, sem telefone ou segredo real.

**Aceite**
- [x] Requisição autenticada ao caminho publicado chega ao handler; rota antiga/duplicada não é necessária.
- [x] Chave ausente ou inválida é recusada por comparação constante; segredo não aparece em logs/respostas.
- [x] JSON inválido retorna erro de cliente; eventos não suportados são reconhecidos e confirmados sem retry.
- [x] Falha ao enfileirar retorna 503; job e tabela de dedupe guardam apenas ID técnico.
- [x] A resposta HTTP não espera o worker nem chama a Evolution.
- [x] Logs do caminho não incluem corpo, texto, remetente, chave ou token.

**Gate**
- `uv run pytest -m integracao tests/integracao/test_api.py -q`
- `uv run ruff check src/tehia/apps/api tests/integracao/test_api.py`

### WAI-02 — Teste vertical automatizado do webhook à resposta

**Objetivo:** ter um teste de regressão que prove a conexão entre o evento HTTP e a aplicação, sem depender da Evolution hospedada nem de um telefone.

**Arquivos esperados**
- `tests/integracao/conversa/test_webhook_pipeline.py`
- `tests/unit/evolution/fixtures/`
- `tests/fakes/` (somente se faltar um fake necessário; reutilizar os existentes)
- Pontos de composição de `src/tehia/apps/api/` e `src/tehia/apps/worker/`, apenas se necessários para injetar dependências no teste

**Dependências:** WAI-01, S10, S11, MC-16/17; para os cenários de fluxo, MC-21 e FL-20. Testes com banco devem seguir ADR 0019 e rodar um por vez.

**Definition of Ready**
- [x] O webhook persiste a chave de idempotência antes de enfileirar; falha na fila retorna erro e deixa o pendente elegível para retry.
- [x] A composição executa o worker com `FakeCanal`, sem número real ou chamadas HTTP à Evolution.
- [x] O job guarda somente o ID; texto normalizado fica pendente até concluir e não é registrado em logs.

**Aceite**
- [x] O teste envia pelo `TestClient` uma fixture sintética de `messages.upsert` ao endpoint real.
- [x] O worker chama `ProcessadorEntrada`; o eco mínimo só opera com remetente e conteúdo sintético autorizados.
- [x] A resposta é capturada pelo `FakeCanal`; nenhuma chamada de rede é feita.
- [x] Reenviar o mesmo ID não cria um segundo job; após concluir, o ID continua deduplicado.
- [x] O teste Postgres prova persistência, reentrega de pendente e remoção do texto após processamento; falha da fila retorna 503.
- [x] O job não inclui texto, remetente nem segredo.

**Gate**
- `docker compose -f compose.dev.yml up -d --wait postgres`
- `uv run pytest -m integracao tests/integracao/conversa/test_webhook_pipeline.py -q`
- `uv run pytest tests/unit/worker tests/contrato/test_canal.py -q`

### WAI-03 — Fumaça operacional controlada com WhatsApp real

**Objetivo:** completar S14 com um procedimento reproduzível que confirme callback, resposta e evidência mínima antes do beta. É uma verificação manual; nunca roda em CI.

**Arquivos esperados**
- Atualizar o aceite de S14 em `docs/planejamento/card-esqueleto-arquitetura.md`
- Evidência no PR ou registro operacional ligado ao card; não salvar tokens, telefones nem conversas

**Dependências:** S10–S12, WAI-01/02, MC-17 e um fluxo de eco/teste explicitamente habilitado; operador pareia o QR e configura a callback da Evolution.

**Definition of Ready**
- [ ] Número de teste pertence ao operador e está autorizado para este ensaio; não usar participantes nem conteúdo real.
- [ ] Evolution e API estão na rede prevista e a URL de callback alcança o endpoint autenticado.
- [x] Eco fica desligado por padrão e só responde ao JID permitido com o padrão sintético completo `teste-wa-*`; texto livre nunca é ecoado.
- [x] Existe texto sintético identificável (`teste-wa-<nonce>`) e procedimento para desligar o eco ao fim.

**Aceite**
- [ ] Uma mensagem de texto sintética enviada do número de teste percorre Evolution→webhook→fila→worker→adaptador real de `CanalPort`, e a resposta chega ao mesmo número de teste.
- O teste confirma no log apenas IDs técnicos permitidos e horários; não captura conteúdo, número ou chave.
- Registra-se manualmente: versão da Evolution, horário de envio/recebimento, sucesso/falha do callback, status da resposta e atraso observado. Uma amostra não é apresentada como métrica p95.
- Payload usado para fixture só é guardado após sanitização e revisão; sem dados reais.
- O eco e o QR de teste ficam desativados/isolados após o ensaio; falha não habilita envio automático a usuários.
- Enquetes/votos são testados separadamente pelo OpenSpec 2.1 e FL-07/08; não se declara suporte a voto com base apenas na fumaça de texto.

**Gate**
- Checklist executado pelo operador; evidência revisada no PR.
- `uv run pytest -m integracao tests/integracao/conversa/test_webhook_pipeline.py -q` permanece verde antes da fumaça.

### Procedimento manual local

1. Copie `.env.example` para `.env`; configure chaves próprias e `DATABASE_URL=postgresql+psycopg://tehia:tehia@postgres:5432/tehia`.
2. Deixe `ECO_ATIVO=false` inicialmente. Inicie `docker compose -f docker-compose.yml -f compose.dev.yml up -d --build --wait`.
3. Na API da Evolution (`http://localhost:8081/docs`), crie a instância `tehia` com `qrcode=true`, consulte `/instance/connect/tehia` e pareie o QR usando somente um número de teste autorizado. Use a chave Evolution somente no header `apikey`.
4. Configure o webhook da instância com `POST /webhook/set/tehia`, autenticação Evolution `apikey`, e este corpo:

   ```json
   {
     "webhook": {
       "enabled": true,
       "url": "http://api:8000/webhook/evolution",
       "headers": {"X-API-Key": "<WEBHOOK_APIKEY>"},
       "byEvents": false,
       "base64": false,
       "events": ["MESSAGES_UPSERT"]
     }
   }
   ```

5. Defina `ECO_DESTINO_TESTE` com o JID individual completo do remetente permitido e `ECO_ATIVO=true`; aplique as mudanças com `docker compose -f docker-compose.yml -f compose.dev.yml up -d --force-recreate api worker`.
6. Do remetente permitido, envie somente `teste-wa-<nonce>` (nonce alfanumérico/hífen, de 1 a 48 caracteres). A resposta deve repetir o texto. Outras mensagens não recebem eco.
7. Desligue imediatamente `ECO_ATIVO`, recrie `api` e `worker` com o mesmo comando, remova/desabilite a callback de teste e pareie/despareie a instância conforme necessário. Não ative logs de payload da Evolution nem use dados pessoais.

O overlay de desenvolvimento publica a Evolution apenas em `127.0.0.1:8081`; a composição de produção não publica essa porta.

## 4. Estratégia de teste para as features

1. **Unitário e contrato (cada alteração):** testar fluxos com `FakeCanal`; testar normalização e requests Evolution com fixtures e `httpx.MockTransport`. Nenhuma feature deve precisar de WhatsApp real para passar CI.
2. **Integração automatizada (merge/gate):** WAI-02 cobre uma mensagem sintética pelo endpoint e worker; MC-21/FL-20 cobrem os caminhos de domínio/fluxo. Executar Postgres em um worker por vez.
3. **Smoke real (marcos operacionais):** WAI-03 para o canal de texto; OpenSpec 2.1 para viabilidade de enquete/voto. Limitar ao número de teste e conteúdo sintético.

Para cada feature futura, acrescentar casos de fluxo no teste local com fake. Só abrir um ensaio real quando a feature depende de capacidade exclusiva do canal (por exemplo, formato de enquete ou mídia); registrar o payload sanitizado e a versão do adaptador.

## 5. Sequência e paralelismo

```text
S8 + S10 + S11
       |
     WAI-01
       |
S12 + MC-16/17 + MC-21 + FL-20
       |
     WAI-02
       |
     WAI-03 (manual, com operador e número de teste)
```

- WAI-01 e WAI-02 estão implementados; o gate local depende de aplicar `0003_mensagens_pendentes` ao Postgres de desenvolvimento.
- WAI-03 é o último gate e depende de QR, callback e configuração do ambiente pelo operador.
- FL-07/08 pode desenvolver adaptador de enquete com `MockTransport` em paralelo; o ensaio real de voto segue o OpenSpec 2.1.

## 6. Pontos de atenção para decisão/revisão

- O caminho duplicado foi eliminado; o único endpoint é `POST /webhook/evolution`.
- A fonte oficial consultada da Evolution aceita headers customizados; o procedimento configura `X-API-Key`. A entrega desse header pela imagem exata `v2.1.0` será confirmada no smoke manual. O campo `apikey` do corpo não é usado nem persistido.
- O job Procrastinate persiste apenas o ID técnico; o texto fica na tabela pendente até o worker concluir, sem payload bruto nos logs.
- Evolution é conexão não oficial e descartável nesta fase. Os testes reais são de baixa frequência e exclusivamente operacionais; nunca usar dados de saúde ou de participantes.
