# Guia do PM: produto, status e mapa da documentação

Escrito em 16/12/2026 para quem chega agora ao projeto. Base: [project-status.md](project-status.md) (código auditado em `origin/main` `77af55c`). Este guia aponta para os documentos; não os substitui. Se algo aqui divergir do status, vale o status.

## 1. O produto em poucas linhas

- **Problema:** adultos com TDAH esquecem compromissos e tarefas, e apps de organização exigem justamente o que falha (lembrar de abrir o app). Apps de saúde mental retêm muito pouco.
- **Público:** adultos (18+) com TDAH no Brasil que usam WhatsApp todo dia. Menores ficam fora.
- **Proposta:** a **Tehia**, uma "secretária digital" que mora no WhatsApp. A pessoa manda texto, áudio ou encaminha uma mensagem; a Tehia transforma em tarefa e lembra na hora certa, com tom acolhedor e sem culpa.
- **Lançamento planejado:** o **Desafio 21 dias de 2027** (02 a 22/01), uma turma de até 150 pessoas, com inscrições a partir de 26/12. Hoje o canal é o WhatsApp **não oficial** (Evolution API); a troca pela API oficial da Meta está prevista para janeiro.

**Regras inegociáveis** (fonte: [CLAUDE.md](../../CLAUDE.md), seção "Regras de produto"):
1. Nenhum dado de saúde nesta fase: não perguntar diagnóstico, remédio nem humor. Única exceção já decidida: a "bateria do dia" (baixa/média/cheia), opcional e atrás de flag.
2. Nunca alegar que trata TDAH, melhora sintomas ou reduz medicação.
3. Protocolo de crise: **fora desta entrega** (decisão do Joel, 16/12). Quando voltar à pauta, será fixo e **sem IA**: palavras-chave disparam mensagem com CVV 188 e SAMU 192, pausam os lembretes e avisam um humano.
4. Áudio é transcrito e descartado, nunca guardado.
5. Lembrete em até 3 toques (Fiz / Adiar 15 min / Hoje não); "Fiz" cancela os próximos. Duas faltas seguidas reduzem o ritmo ("teto inteligente").
6. A pessoa controla tudo por comandos: APAGAR, PAUSAR, VOLTAR, AJUDA.

## 2. Glossário rápido

| Termo | Significado |
|---|---|
| **Ondas W0–W3** | Fases de entrega de dezembro: W0 testes rápidos, W1 base (lembrete, captura, crise), W2 beta fechado, W3 campanha de inscrições. Ver [etapa8 §1](../etapa8_implementacaoMVP.md) |
| **P0–P3** | Entregas do Desafio (P0 = W2 enxuta; P1 card do dia 7 e bateria; P2 guildas e ranking; P3 oferta paga e planos). Vêm da mudança `desafio-ano-novo-2027` |
| **F5** | Transição para a versão oficial em janeiro (Meta Business, parecer jurídico, psicólogos) |
| **OpenSpec** | Ferramenta onde cada mudança de comportamento vira uma pasta com proposta, desenho, especificação e lista de tarefas, em `openspec/changes/` |
| **ADR** | *Architecture Decision Record*: registro curto de uma decisão técnica, em [`docs/adrs/`](../adrs/) |
| **Cards** | Pacotes de trabalho com ID (MC = motor de conversa, FL = fluxos, WAI = integração WhatsApp, TD = Desafio 21 dias) |
| **Flag** | Chave liga/desliga de uma funcionalidade (ex.: `bateria_ativa`, `enquete_ativa`). Permite subir código desligado e ligar depois |
| **Enquete / resposta numerada** | Como a Tehia faz perguntas com opções: enquete do WhatsApp, com "responda 1, 2 ou 3" como reserva |
| **Go-live da base** | Primeira abertura real para um grupo pequeno (10 pessoas) |
| **Evolution API** | Conector não oficial do WhatsApp; risco de banimento do número |
| **D3/D7/D14/D30** | Retenção: % de pessoas ainda ativas no dia 3, 7, 14, 30 |

## 3. Status atual em linguagem de produto

**Em uma frase:** a conversa básica está construída e testada, mas **nada está no ar** e **o lembrete, que é o coração do produto, ainda não existe**.

| O usuário consegue... | Hoje |
|---|---|
| Se cadastrar com consentimento | Sim, em ambiente de teste |
| Mandar tarefa por texto, áudio ou mensagem encaminhada | Sim, em teste (depende de chaves de IA e transcrição) |
| Usar APAGAR, PAUSAR, VOLTAR, AJUDA | Sim, em teste |
| Disparar o protocolo de crise | Sim, mas o aviso ao humano não está configurado |
| **Receber o lembrete de 3 toques** | **Não**: a tarefa é agendada e o disparo é descartado |
| Responder por enquete do WhatsApp | Não: desligada e incompatível com o formato real |
| Fechamento do dia, pontos, meta | Parcial, atrás de flag que não chega ao servidor |
| Guildas, ranking, cards, portal web | Não (o `portal/` é só protótipo com dados fictícios) |

**Números:** 111 tarefas em 9 mudanças OpenSpec; 19 feitas, 17 parciais, 75 não feitas. Detalhe por mudança e por card em [catalogo.md](catalogo.md).

Atualização de 17/12: o protocolo de crise está fora desta entrega (decisão do Joel, 16/12). Os PRs #6 e #7 (lembrete de 3 toques e check-in da manhã) já estão na `main`. Em 16/12 à noite, os PRs #3 e #4 (imagem Docker, compose e testes) já estão na `main`, com CI verde; ver [project-status.md](project-status.md).

**Bloqueadores do go-live** (lista técnica em [project-status.md](project-status.md)): o lembrete de 3 toques já está na `main`, mas falta o teto de ritmo e a recuperação de atrasos; o teste com um número real de WhatsApp não tem registro. Backup e monitor estão adiados por decisão do Joel. A imagem e os testes deixaram de ser bloqueio, mas ainda não há deploy verificado.

## 4. Escopo do MVP

**Decisões do Joel em 16/12 (prevalecem sobre qualquer documento):**
- O MVP é **gratuito**: sem pagamento nem oferta paga.
- **Fora do MVP:** oferta paga por Pix; "quebra isso" (quebrar tarefa com IA); check-in de remédio e de humor; relatório ao psicólogo e resumo pré-consulta; aliado familiar; resumo semanal.

**Dentro (núcleo já assumido pelos documentos vigentes):** cadastro com consentimento, captura de tarefas, lembrete de 3 toques com teto, comandos de controle. O protocolo de crise saiu do MVP (16/12).

**Preview para o cliente final** (simulado em 16/12, com WhatsApp e IA falsos):
- **Mostrável hoje:** cadastro, crise, APAGAR/PAUSAR/VOLTAR/AJUDA, tarefa por texto, áudio e mensagem encaminhada, resposta numerada.
- **Com pouco trabalho:** lembrete com Fiz/Adiar, check-in da manhã, resumo noturno (sem a linha de pontos). O portal só como maquete.
- **Cuidados:** hoje a Tehia responde "Anotado" e não lembra; frases como "vou morrer de rir" disparam o protocolo de crise.
- **Para testar no WhatsApp real:** chip pareado, chaves de IA e transcrição, número do operador e um servidor no ar.

**A decidir (nada decidido ainda):** o restante não foi classificado. O [parecer](parecer-2026-12-16.md) **sugere** manter/adiar/cortar (ex.: adiar enquete, pontos, bateria, áudio opcional; cortar guildas, ranking, planos, portal). É sugestão, não decisão. Atenção: o parecer ainda lista "oferta por Pix manual" em "manter", o que caiu com a decisão de hoje.

## 5. Calendário e riscos

| Marco | Plano original ([etapa8](../etapa8_implementacaoMVP.md)) | Situação |
|---|---|---|
| Go-live da base (10 pessoas) | 17/12 | **Inviável**; nova data a decidir. O parecer sugere testar com 3–4 pessoas e abrir por volta de 21–23/12 |
| Beta e congelamento do dia 1 | 17–20/12 | Em risco (depende do go-live) |
| Inscrições | 26/12 | Em risco; o parecer sugere reduzir a turma ou adiar o Desafio se não houver estabilidade em 26/12 |
| Desafio 21 dias | 02–22/01/2027 | Mantido nos documentos |
| Guildas/ranking (P2) | 09/01 | Sugerido cortar; não decidido |
| Oferta paga (P3, dia 14) | 15/01 | **Fora** (MVP gratuito) |
| Transição para canal oficial (F5) | 05–31/01 | Não iniciada |

**Riscos de produto:** banimento do número (canal não oficial derruba o piloto); lista de crise sem revisão de psicólogo e com falsos positivos que pausam a pessoa; regra de retenção de dados contraditória; servidor doméstico (queda de luz/internet, ver [deploy](../deploy_homeserver_coolify.md) §5).

## 6. Decisões em aberto e contradições (onde o PM mais ajuda)

**Pendentes com o Joel** (de [project-status.md](project-status.md)): nova data do go-live; reter ou apagar dados após 22/01; manter a crise no MVP e quem revisa a lista; cortar guildas, planos e portal; **qual métrica de sucesso substitui a conversão de 10%**, já que não há cobrança.

**Contradições já registradas** (tabela em [parecer-2026-12-16.md](parecer-2026-12-16.md)): retenção LGPD, dado de saúde, crise no MVP, metas de conversão (5/10/20%), idioma do código, portal, hospedagem, textos velhos.

**Contradições adicionais encontradas neste levantamento (ainda não registradas):**

| Tema | Conflito |
|---|---|
| Plano grátis/premium | A mudança [desafio-ano-novo-2027](../../openspec/changes/desafio-ano-novo-2027/proposal.md) define planos (premium com 3 toques, áudio, encaminhada) e Pix manual; conflita com o MVP gratuito de hoje |
| Google Agenda | [etapa3 §13.5](../etapa3_planoMVP.md) diz "mantida no MVP (decisão do Joel)"; etapa8 manda para F5 e a mudança do Desafio a exclui |
| Aliado familiar | etapa3 §13.4 recomenda "já no MVP"; decisão de hoje o tira |
| Bateria do dia | [CLAUDE.md](../../CLAUDE.md), `openspec/config.yaml` e a mudança `flag-bateria-ativa` dizem "apagada ao fim da fase"; etapa8 §9 decidiu manter dados com consentimento |
| Mockups | [telas](../telas/README.md) mostram "quebra isso" (agora fora) e botões (hoje o canal usa enquete/número) |
| Lembrete | etapa3 §3.3 usa "Adiar 30 min"; regra vigente é 15 min |
| "Check-in da manhã" | Entregável da W1 sem especificação própria; não confundir com o check-in de remédio/humor, que está fora |
| Dia 1 do Desafio | etapa8 §5 prevê "quebrar metas em ações da semana"; precisa ficar claro se isso usa IA (o "quebra isso" saiu) |
| Specs vigentes | CLAUDE.md diz que as specs vigentes ficam em `openspec/specs/`, mas a pasta está vazia: nada foi arquivado, então nenhuma mudança é "vigente" formalmente |
| Referência quebrada | `openspec/config.yaml` ainda aponta para `docs/arquitetura/motor_arquitetura.md`, removido hoje |
| Nome da marca | [marca](../marca/README.md) fala em "Téia" e risco de registro no INPI para "TEIA"; o produto se chama Tehia |
| Custos | A [planilha](../custos_MVP_WhatsApp.xlsx) (07/12) calcula equilíbrio com assinatura paga (ARPU R$21); não reflete o MVP gratuito |
| Status em CLAUDE.md | A seção "Estado (11/12)" ainda traz go-live em 17/12 e conversão de 10% |

## 7. Métricas e hipóteses

- **Hipóteses originais** (H1–H7, com metas): [etapa3 §1](../etapa3_planoMVP.md). As ligadas a pagamento (H5), clínico (H3, H4) e custo da API oficial (H6) não se aplicam a este MVP gratuito sem dado de saúde.
- **North-star proposta:** semanas ativas com 1+ tarefa concluída por usuário ([etapa3 §6](../etapa3_planoMVP.md)).
- **Métricas previstas para o beta e o Desafio** ([etapa8 §3 e §5](../etapa8_implementacaoMVP.md)): resposta ao 1º toque, % "Hoje não", horas de suporte, custo por ativo/dia, D3 ≥ 60% (inferência), D7, D14, zero perda de lembrete em 48 h.
- **Lacuna:** sem conversão, falta o critério de "seguir / ajustar / parar" ao fim do Desafio. Também não há painel de métricas: a observabilidade prevista (Grafana, ADR 0013) não está ligada, e nada roda em produção para gerar dados.
- [metrics.md](metrics.md) mede o avanço do **desenvolvimento** (tarefas), não do produto.

## 8. Mapa da documentação

Legenda: **V** = vigente · **P** = parcialmente desatualizado · **H** = histórico (contexto, não decisão).

| Pergunta do PM | Onde ler | Confiança |
|---|---|---|
| Onde estamos hoje? | [project-status.md](project-status.md) | V (único status oficial) |
| Quanto falta, tarefa a tarefa? | [catalogo.md](catalogo.md) | V (os checkboxes nos `tasks.md` **não** estão atualizados) |
| O que está torto e o que cortar? | [parecer-2026-12-16.md](parecer-2026-12-16.md) | V como diagnóstico; recomendações são sugestões |
| O que foi feito e quando? | [progress.md](progress.md), [handoff.md](handoff.md) | V (handoff é técnico) |
| Regras do produto | [CLAUDE.md](../../CLAUDE.md) | V nas regras; P no "Estado" |
| Plano de entrega e calendário | [etapa8_implementacaoMVP.md](../etapa8_implementacaoMVP.md) | P (datas vencidas, oferta paga e conversão) |
| Visão de MVP, jornadas, hipóteses, jurídico | [etapa3_planoMVP.md](../etapa3_planoMVP.md) | H (prevê remédio, humor, clínico, Pix; use §1, §6, §9, §10 como referência) |
| Especificação do Desafio (pontos, guildas, planos) | [desafio-ano-novo-2027](../../openspec/changes/desafio-ano-novo-2027/proposal.md) | P (planos e oferta conflitam com o MVP gratuito) |
| Lembrete (o núcleo) | [lembrete-tres-toques](../../openspec/changes/lembrete-tres-toques/proposal.md) | V (não implementado) |
| Crise | [revisao-lista-crise](../../openspec/changes/revisao-lista-crise/proposal.md) | V |
| Deploy, backup, plano B | [deploy_homeserver_coolify.md](../deploy_homeserver_coolify.md), [deploy-coolify-go-live](../../openspec/changes/deploy-coolify-go-live/proposal.md) | V |
| Outras mudanças OpenSpec (clarificação, configurações, prompts, bateria) | [openspec/changes/](../../openspec/changes/) | V como proposta; o parecer sugere estacionar |
| Decisões técnicas | [docs/adrs/](../adrs/) (0001–0014 aceitas; 0015–0028 propostas) | V; o PM só precisa de 0009–0012, 0014, 0025–0027 |
| Cards do Desafio | [cards-desafio-21-dias.md](../planejamento/cards-desafio-21-dias.md) | P |
| Como testar localmente | [testes-manuais-locais.md](../planejamento/testes-manuais-locais.md), [s14-fumaca-ponta-a-ponta.md](../planejamento/s14-fumaca-ponta-a-ponta.md) | H / P (contagem de testes antiga) |
| Telas e tom de conversa | [telas/README.md](../telas/README.md), etapa3 §3.3 | P (ver contradições) |
| Marca e personagem | [marca/README.md](../marca/README.md) | P (nome e registro em aberto) |
| Custos e ponto de equilíbrio | [custos_MVP_WhatsApp.xlsx](../custos_MVP_WhatsApp.xlsx) | H (modelo pago, 07/12) |

**Material de produto removido hoje** (pesquisa, concorrentes, modelo de negócio). Está no histórico do git; leia sem restaurar, por exemplo `git show 77af55c:docs/projetoTDH.md`:

| Caminho (no commit `77af55c`) | Conteúdo |
|---|---|
| `docs/projetoTDH.md` | Mercado, concorrentes, canvas, unit economics, go-to-market, caso BeConfident |
| `docs/pesquisa/sintese_decisao.md` | Síntese crítica da pesquisa (11/12): o que muda e o que permanece |
| `docs/pesquisa/riscos_oportunidades.md` | Riscos e oportunidades consolidados |
| `docs/pesquisa/meu_assessor.md` | Concorrente brasileiro mais próximo |
| `docs/pesquisa/evidencias_clinicas.md`, `acompanhamento_tdah.md` | Evidência clínica e limites do que se pode alegar |
| `docs/pesquisa/vertente_5.md` | Psicólogos e coaches como canal |

Os demais removidos (`docs/ia/`, `motor_arquitetura.md`, cards antigos, `statusNemotron.md`) são técnicos ou inválidos; o PM pode ignorar.

**Ordem de leitura sugerida (cerca de 2 h):**
1. Este guia e [project-status.md](project-status.md).
2. [CLAUDE.md](../../CLAUDE.md) (regras de produto).
3. [parecer-2026-12-16.md](parecer-2026-12-16.md) e [catalogo.md](catalogo.md).
4. [etapa8](../etapa8_implementacaoMVP.md) §1, §3–§5 e §9.
5. Propostas OpenSpec de [lembrete](../../openspec/changes/lembrete-tres-toques/proposal.md) e do [Desafio](../../openspec/changes/desafio-ano-novo-2027/proposal.md).
6. [etapa3](../etapa3_planoMVP.md) §1–§4 e §6, e as [telas](../telas/README.md), para o tom.
7. Se quiser contexto de mercado: `projetoTDH.md` e `sintese_decisao.md` pelo histórico.

## 9. Como as mudanças entram no projeto

1. **Decisão de produto:** do Joel. Hoje é registrada em [project-status.md](project-status.md) e propagada aos documentos afetados.
2. **Mudança de comportamento:** vira uma proposta OpenSpec (`openspec/changes/<nome>/`: por quê, o quê, fora de escopo, tarefas). É revisada, implementada e, ao final, arquivada; só então passa a valer como especificação em `openspec/specs/`.
3. **Decisão técnica:** vira ADR em [`docs/adrs/`](../adrs/).
4. **Execução:** em cards, feitos por agentes de IA com revisão; código novo entra desligado atrás de flag quando for arriscado.
5. **Registro:** [progress.md](progress.md) ganha uma entrada por tarefa concluída; [handoff.md](handoff.md) diz o próximo passo.

O PM não precisa usar a ferramenta OpenSpec: basta ler o `proposal.md` de cada mudança e propor ajustes em texto.

## 10. Primeiras ações sugeridas ao PM

1. Fechar com o Joel a **métrica de sucesso** do MVP gratuito (substituta da conversão de 10%) e o critério seguir/ajustar/parar ao fim do Desafio.
2. Transformar as sugestões do parecer em **decisão de escopo**: classificar cada item como dentro, preview (cruzando com a análise em curso) ou fora.
3. Propor a **nova data do go-live** e o impacto no calendário (inscrições em 26/12, Desafio em 02/01, tamanho da turma).
4. Resolver as contradições da seção 6, começando por planos/Pix na mudança do Desafio e pela retenção de dados (inclusive a bateria).
5. Definir **quem revisa a lista de crise** (psicólogo) antes de abrir para pessoas de fora.
6. Pedir a atualização das peças que o usuário vê: textos de consentimento e termo de uso, telas sem "quebra isso", landing de inscrição.
7. Decidir o destino da planilha de custos e do modelo de negócio pós-Desafio, já que o MVP não cobra.
