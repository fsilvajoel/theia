# Correções de privacidade antes do beta

## Why

A conferência do código antes do beta mostrou que o comportamento real está aquém do que foi decidido (ADR 0011) e do que a Tehia diz à pessoa. O rascunho `docs/legal/termo-de-uso.md` já admite parte dessas falhas; `docs/deploy/checklist-coolify.md` registra outras.

Confirmado no código:

- As chamadas ao OpenRouter saem sem `zdr`, `data_collection: "deny"` e `require_parameters`.
- A classificação de intenção (atrás de `roteamento_ia_ativo`) envia o texto sem pseudonimização.
- A Evolution guarda cópia das mensagens, sem limpeza e fora do alcance do APAGAR.
- O número é gravado na primeira mensagem; quem recusa continua gravado e lê "Não guardei nada".
- O áudio é baixado e enviado à transcrição antes de qualquer aceite.
- A pergunta de consentimento fala só de nome e horário de check-in: não cobre tarefas, dado sensível, terceiros, transferência internacional, idade 18+ nem versão do termo.
- O aceite só é gravado quando o cadastro termina; quem aceita e vai para a fila da turma fica sem registro de aceite.
- A documentação interativa da API (`/docs`, `/redoc`, `/openapi.json`) fica ligada.
- Nenhuma migração liga RLS nas tabelas; a proteção depende de desligar a Data API à mão.

## What Changes

- Toda chamada ao OpenRouter leva as três restrições, sem fallback que as relaxe; todo texto enviado é pseudonimizado.
- Limpeza periódica da cópia de mensagens da Evolution, e inclusão dela no APAGAR.
- Antes do aceite: nada de transcrição; recusa apaga os dados de verdade; cadastro abandonado expira.
- Aceite gravado no momento em que é dado, com a versão do termo; texto de consentimento completo, incluindo 18+.
- Documentação interativa da API desligada por padrão.
- RLS ligado em todas as tabelas, com teste que impede tabela nova sem RLS.
- Termo de uso e checklist atualizados para descrever o comportamento novo.

Textos, prazos e reaceite são decisões do dono: ver `design.md`, "Perguntas abertas". As tarefas que dependem delas estão marcadas.

## Capabilities

### New Capabilities
- `privacidade-ia`: restrições de privacidade nas chamadas ao provedor de IA.
- `retencao-mensagens-canal`: prazo e apagamento da cópia de mensagens guardada pela ferramenta do canal.
- `consentimento-cadastro`: o que acontece antes, durante e depois do aceite.
- `superficie-exposta`: o que a API e o banco deixam acessível.

### Modified Capabilities

Nenhuma (não há specs vigentes em `openspec/specs/`).

## Impact

- Código: adaptador OpenRouter, etapa de IA, onboarding, entrega de mensagens, APAGAR, worker, composição da API, migrações e textos.
- Configuração nova: acesso do worker ao banco da Evolution, prazo de retenção e chave da documentação da API.
- Docs: `docs/legal/termo-de-uso.md` e `docs/deploy/checklist-coolify.md` (nas tarefas de implementação).

## Fora do escopo

- Protocolo de crise: nada muda; a guarda existente fica como está.
- Redação jurídica final do termo, parecer e RIPD.
- Consentimento da bateria do dia (já separado) e apagamento no fim da fase.
- Retenção dos registros técnicos da fila de tarefas.
- Configuração da conta no provedor de transcrição (ADR 0012), que é manual.
- Deploy, monitoramento e conector Muse (outras changes).
