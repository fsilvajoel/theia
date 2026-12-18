# Catálogo de avanço (`main`, após a onda 7)

"Feito" = checkbox marcado no `tasks.md`: código e teste. Nada roda em deploy.

## Por mudança OpenSpec

| Mudança | Total | Feito | Em aberto |
|---|---|---|---|
| canal-whatsapp-ponta-a-ponta | 6 | 6 | 0 |
| lembrete-tres-toques | 9 | 8 | 1 |
| desafio-ano-novo-2027 | 42 | 32 | 10 |
| flag-bateria-ativa | 6 | 6 | 0 |
| deploy-coolify-go-live | 8 | 2 | 6 |
| revisao-lista-crise | 7 | 0 | 7 |
| governanca-prompts-guardrails-ia | 11 | 0 | 11 |
| gerenciamento-configuracoes-operacionais | 13 | 0 | 13 |
| clarificacao-conversacional-limitada | 9 | 0 | 9 |
| **Total** | **111** | **54** | **57** |

Fora desta entrega, por decisão do Joel: `revisao-lista-crise`, `governanca-prompts-guardrails-ia`, `gerenciamento-configuracoes-operacionais` e `clarificacao-conversacional-limitada`. A única mudança que ainda é trabalho da próxima onda é `deploy-coolify-go-live`.

`desafio-ano-novo-2027`, por tarefa:
- Feito: 1.1, 2.2 a 2.5, 3.1 a 3.4, 4.2 a 4.8, 5.1 a 5.3, 6.1 a 6.3, 7.1, 7.2 e 8.1 a 8.8
- Aguarda o Joel: 1.2 (revisão da etapa 8), 2.1 (voto real), 10.1 (ensaio)
- Parcial: 4.1 (reversão da migração não verificada)
- Fora desta entrega: 3.5, 9 (planos e oferta), 10.2

## Fluxos de ponta a ponta

| Fluxo | Alcançável por mensagem? |
|---|---|
| Cadastro, captura, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada | Sim |
| Lembrete de 3 toques | Sim; teto e recuperação dependem de configuração |
| Peso de tarefa já salva (comando "peso") | Sim |
| Inscrição na turma | Sim, no aceite do cadastro |
| Pontos no "Fiz" | Sim |
| Meta diária (comando META e pergunta no check-in), resumo noturno de 3 linhas | Sim, atrás de `FECHAMENTO_ATIVO` |
| Fila de espera com promoção ao abrir vaga | Sim; aviso da promoção pelo canal pendente |
| Convite, bateria, guildas | Só com as flags ligadas (desligadas) |
| Cards dos dias 7 e 21 | Só com `CARDS_ATIVOS` ligado; envio real de imagem testado |
| Enquete | Não (desligada; formato do voto não confirmado) |

# Mapa do código (`src/tehia/`)

| Diretório | O que faz | Estado |
|---|---|---|
| `apps/api` | Recebe o webhook, grava, enfileira; `/health` | Pronto |
| `apps/worker` | Monta o motor e executa a fila | Lembrete e check-in ligados |
| `adaptadores/banco` | Sessão, transação, repositórios técnicos | Pronto |
| `adaptadores/evolution` | WhatsApp (enviar, ler webhook, baixar áudio) | Pronto; `enquetes.py` sem uso |
| `adaptadores/openrouter`, `groq` | IA e transcrição | Prontos (exigem chave) |
| `adaptadores/procrastinate` | Fila e agendamento | Funciona; importa `apps` (camada invertida) |
| `adaptadores/configuracao`, `relogio` | Flags por ambiente; hora | `adaptador.py` (tabela) sem uso |
| `shared/` | Interfaces (`portas`), tipos da conversa, utilitários | Pronto; há arquivos sem uso |
| `modulos/conversa` | Decide o que fazer com cada mensagem | Pronto |
| `modulos/usuarios`, `comandos`, `perguntas` | Cadastro, comandos, perguntas abertas | Prontos |
| `modulos/captura` | Mensagem vira tarefa | Pronto |
| `modulos/pontuacao` | Pontos, meta, sequência, resumo | Pronto; fechamento atrás de `FECHAMENTO_ATIVO` |
| `modulos/cards`, `guildas`, `cutucada` | Cards dos dias 7 e 21, guildas e ranking, convite | Prontos, atrás de flags |
| `modulos/turmas` | Turma, vagas, fila, promoção e limite diário | Pronto; falta o aviso da promoção |
| `modulos/crise` | Detector por palavras (termos em `.toml`, não no código) | Funciona |
| `modulos/lembretes` | Lembretes de 3 toques, teto e recuperação | Pronto (na integração) |
| `modulos/_referencia` | Exemplo de padrão | Só testes |
| `observabilidade` | Filtro de campos nos logs | **Nunca chamado** |

## Caminho de uma mensagem

`apps/api/rotas/webhook_evolution.py` → grava → fila → `apps/worker/processador.py` → `apps/worker/composicao.py` → `modulos/conversa/app/processar_entrada.py` → roteador (crise, proativo, opção, comando, fluxo ativo, cadastro, regra, IA, captura) → `modulos/conversa/app/executor.py` (grava, envia, agenda).

## Sobre `casos_de_uso`

Caso de uso é código e deve ficar em `modulos/`. A pasta solta em `pontuacao` (e parte de `captura`) é que foge das ADRs 0002/0016, que pedem `modulos/<modulo>/<agregado>/` ou `app/`. Corrigir depois do go-live.
