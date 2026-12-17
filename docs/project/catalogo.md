# Catálogo de avanço (16/12, `origin/main` `77af55c`)

"Feito" = código e teste. Não significa publicado: hoje nada roda no deploy. Os checkboxes dos `tasks.md` **não** foram atualizados (só `canal-whatsapp` está marcado).

## Por mudança OpenSpec

| Mudança | Total | Feito | Parcial | Não feito |
|---|---|---|---|---|
| canal-whatsapp-ponta-a-ponta | 6 | 6 | 0 | 0 |
| desafio-ano-novo-2027 | 42 | 12 | 6 | 24 |
| deploy-coolify-go-live | 8 | 1 (sem teste) | 1 | 6 |
| lembrete-tres-toques | 9 | 0 | 1 | 8 |
| revisao-lista-crise | 7 | 0 | 3 | 4 |
| governanca-prompts-guardrails-ia | 11 | 0 | 4 | 7 |
| gerenciamento-configuracoes-operacionais | 13 | 0 | 1 | 12 |
| clarificacao-conversacional-limitada | 9 | 0 | 0 | 9 |
| flag-bateria-ativa | 6 | 0 | 1 | 5 |
| **Total** | **111** | **19** | **17** | **75** |

`desafio-ano-novo-2027`, por tarefa:
- Feito: 1.1, 1.2, 2.2, 2.3, 3.1, 3.2, 3.3, 3.5, 4.1, 4.4, 4.6, 4.8
- Parcial: 2.4 (voto real), 3.4 (original fica pendente até concluir), 4.2, 4.3 e 4.7 (sem ligação), 5.3 (turma fixa)
- Não feito: 2.1, 2.5, 4.5, 5.1, 5.2, 6 a 10

## Cards

| Cards | Estado |
|---|---|
| MC-01 a MC-21 (motor) | Feito; lista de crise (MC-10) é rascunho; testes de MC-11 vermelhos |
| FL-01–04, 06–11, 13–19 | Feito; enquete e voto (FL-07/08) só simulados |
| FL-05, FL-12, FL-20 | Parcial (falta lembrete; e2e do card não existe com o nome citado) |
| WAI-01, WAI-02 | Feito |
| WAI-03 (fumaça real) | Sem registro |
| TD-01, TD-02 | Parcial (sem pontos no "Fiz", sem escolha de meta) |
| TD-03 a TD-10 | Não feito |

## Ondas (etapa8)

| Onda | Estado |
|---|---|
| W0 | Parcial: deploy quebrado, enquete real não testada |
| W1 | Parcial: faltam 3 toques, teto, recuperação e check-in |
| W2 | Parcial: fechamento atrás de flag, sem pontos, turma ou ensaio |
| W3, P1–P3, F5 | Não feito (`portal/` é PWA com dados fictícios) |

## Fluxos de ponta a ponta

| Fluxo | Alcançável por mensagem? |
|---|---|
| Cadastro, captura, APAGAR/PAUSAR/VOLTAR/AJUDA, pergunta numerada | Sim |
| Crise | Sim; alerta ao operador não configurado |
| Fechamento do dia | Registrado, mas a flag não chega ao container |
| Lembrete | **Não** |
| Enquete | **Não** (desligada; formato de voto não bate com o da Evolution) |

# Mapa do código (`src/tehia/`)

| Diretório | O que faz | Estado |
|---|---|---|
| `apps/api` | Recebe o webhook, grava, enfileira; `/health` | Pronto |
| `apps/worker` | Monta o motor e executa a fila | Sem lembrete e check-in |
| `adaptadores/banco` | Sessão, transação, repositórios técnicos | Pronto |
| `adaptadores/evolution` | WhatsApp (enviar, ler webhook, baixar áudio) | Pronto; `enquetes.py` sem uso |
| `adaptadores/openrouter`, `groq` | IA e transcrição | Prontos (exigem chave) |
| `adaptadores/procrastinate` | Fila e agendamento | Funciona; importa `apps` (camada invertida) |
| `adaptadores/configuracao`, `relogio` | Flags por ambiente; hora | `adaptador.py` (tabela) sem uso |
| `shared/` | Interfaces (`portas`), tipos da conversa, utilitários | Pronto; há arquivos sem uso |
| `modulos/conversa` | Decide o que fazer com cada mensagem | Pronto |
| `modulos/usuarios`, `comandos`, `perguntas` | Cadastro, comandos, perguntas abertas | Prontos |
| `modulos/captura` | Mensagem vira tarefa | Falta ligar concluir e alterar peso |
| `modulos/pontuacao` | Pontos, meta, sequência | Só o fechamento ligado |
| `modulos/crise` | Detector por palavras (termos em `.toml`, não no código) | Funciona |
| `modulos/lembretes` | Lembretes | **Vazio** |
| `modulos/_referencia` | Exemplo de padrão | Só testes |
| `observabilidade` | Filtro de campos nos logs | **Nunca chamado** |

## Caminho de uma mensagem

`apps/api/rotas/webhook_evolution.py` → grava → fila → `apps/worker/processador.py` → `apps/worker/composicao.py` → `modulos/conversa/app/processar_entrada.py` → roteador (crise, proativo, opção, comando, fluxo ativo, cadastro, regra, IA, captura) → `modulos/conversa/app/executor.py` (grava, envia, agenda).

## Sobre `casos_de_uso`

Caso de uso é código e deve ficar em `modulos/`. A pasta solta em `pontuacao` (e parte de `captura`) é que foge das ADRs 0002/0016, que pedem `modulos/<modulo>/<agregado>/` ou `app/`. Corrigir depois do go-live.
