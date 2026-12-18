# Projeto TDH: Etapa 8, ondas de implementação do MVP da Tehia

_Escrito em 07/12/2026; reorganizado em ondas em 11/12/2026. Go-live da base em 17/12, beta de 17 a 20/12, inscrições em 26/12, Desafio de 02 a 22/01/2027. Nome da assistente: **Tehia** (personagem em `marca/personagem/`; versão coque com lápis). Legenda: [I] inferência, [verificar] confirmar, **(aprovado em 11/12/2026)** vem da mudança `openspec/changes/desafio-ano-novo-2027/`, aprovada pelo Joel mas ainda não implementada nem arquivada._

**Decisões:**
1. **Base em Python** (decisão do Joel, 07/12): FastAPI + PostgreSQL no Supabase (ADR 0009) + Procrastinate (ADR 0010) + Evolution API. O código é aproveitado em janeiro, trocando só o adaptador de canal pela API oficial. As escolhas de banco, fila, LLM, transcrição, observabilidade e painel seguem os ADRs 0009 a 0014 (`docs/adrs/`).
2. **Hospedagem no homeserver do Joel com Coolify** (decisão do Joel, 07/12). Detalhes em `deploy_homeserver_coolify.md`.
3. **Conversão mínima de 10%** na oferta paga do fim do Desafio (recomendação assumida).
4. Repositório: github.com/fsilvajoel/theia.
5. **Decisões de 11/12 (Joel):** go-live da base em 17/12 (antes 14/12); beta de 17 a 20/12; o congelamento de 20/12 vale só para o que entra no dia 1 do Desafio (02/01), e o que vier depois entra atrás de flag; ORM **SQLAlchemy 2 + Alembic** (no lugar de "migrações em SQL"); inscrições em 26/12, Desafio de 02 a 22/01/2027, teto de 150 na turma 1.
6. **Painel Next.js do ADR 0014 fica para janeiro.** Até lá, configuração e flags por variável de ambiente ou tabela SQL; a base só tem API e worker. Atualização de 17/12: o protocolo de crise está fora desta entrega (decisão do Joel, 16/12); as menções a crise nas tabelas abaixo são do plano original e não são requisito do go-live.
7. **Bateria do dia (aprovado em 11/12/2026):** sai da P0 e vai para a P1, opcional e atrás de flag. É percepção do usuário, tratada como dado comum (decisão do Joel, 17/12): não é dado de saúde.

## 1. Visão das ondas

W0 e W1 são a base; W2 a W3 preparam o dia 1 do Desafio; P1 a P3 são entregas posteriores, atrás de flag. Os nomes P0 a P3 vêm da mudança **(aprovado em 11/12/2026)**: a W2 equivale à P0 enxuta.

| Onda | Datas | Conteúdo | Critério de saída |
|---|---|---|---|
| **W0. Testes rápidos** | 11–13/12 | Compose no Coolify; Evolution pareada; eco; teste do voto da enquete (task 2.1 da mudança); teste da Luna e da Gemma com frases em português (ADR 0011); ADR de arquitetura Python e esqueleto; spec da base | Payload real do voto registrado; eco ok; ADR e spec aceitos |
| **W1. Base** | 13–17/12 | Crise sem IA, onboarding e consentimento, comandos APAGAR/PAUSAR/VOLTAR/AJUDA, `perguntar` (enquete + número de reserva), captura por texto/áudio com confirmação, 3 toques + teto inteligente + recuperação de atrasos, check-in da manhã | 10 pessoas por 24 h sem intervenção; backup restaurado. **Go-live 17/12** |
| **W2. P0 enxuta + beta** | 17–20/12 | Peso/pontos/meta pelo histórico, `fechar_dia`, resumo noturno, coringa/resgate, turma/vagas/fila/lotes, captura de mensagem encaminhada **(aprovado em 11/12/2026)** | Ensaio acelerado (1 dia = 1 hora) ok; 20–30 pessoas; D3 ≥ 60% [I]; zero perda de lembrete em 48 h; **congelamento 20/12** |
| **W3. Campanha** | 21/12–01/01 | Só correções; cutucada de convite com código atrás de flag (até 24/12; senão link `wa.me` fixo); landing; VPS reserva frio antes de 26/12 | Inscrições abertas em 26/12; número sem bloqueio; 100–150 inscritos até 01/01 |
| **P1** | até 07/01 | Card do dia 7; bateria do dia atrás de flag **(aprovado em 11/12/2026)** | Card gerado no ensaio |
| **P2** | até 08/01 | Apelido, guildas, ranking (WhatsApp e web), cutucada de guilda **(aprovado em 11/12/2026)** | Liberação em 09/01 |
| **P3** | até 13/01 | Oferta do dia 14 (15/01), planos (regras de acesso), card do dia 21 **(aprovado em 11/12/2026)** | Oferta enviada em 15/01 |
| **F5. Transição** | 05–31/01 (paralelo) | Preparar a versão oficial | Meta Business verificado, parecer jurídico, núcleo em código, psicólogos para o piloto clínico |

Os 10 cards técnicos de execução P0–P3, com DoR/DoD, aceite, dependências, testes e estratégia de paralelismo, estão em [`planejamento/cards-desafio-21-dias.md`](planejamento/cards-desafio-21-dias.md).

**Estado em 17/12 (P0 a P3)**, conforme `project-status.md` e `handoff.md`. [I] = correspondência inferida entre os nomes das ondas do status e P0 a P3; "a confirmar" = o status não informa.
- **P0** (W2 enxuta, 17–20/12): em andamento. Lembrete com teto e recuperação, turmas com vagas e fila e correção de peso estão na `main` (PR #8) [I]; onda 2 concluída com duas parciais (PR #10) [I]. Fechar dia, resumo noturno, coringa/resgate e captura encaminhada: a confirmar. Ensaio com 10 pessoas depende do Joel. Nada está no ar: deploy adiado.
- **P1** (até 07/01): card do dia 7 na `main` (PR #11), atrás de flag e desligado por padrão; envio real testado em 17/12. Bateria do dia: 1.1, 1.2, 2.1, 2.2 e 3.1 feitos, 2.3 parcial; textos aguardam aprovação do Joel. "Wrapped" como card do dia 7 (decisão de 11/12): a confirmar.
- **P2** (até 08/01, liberação em 09/01): apelido, guildas e página web do ranking feitos, incluindo a fase 2 (bloqueio e aviso do dia 8, ranking de domingo, cutucadas, entrada pelo link). Mergeados na `main` pelo PR #12 (commit `6f93e7e`), atrás de flag desligada por padrão.
- **P3** (até 13/01): planos e oferta paga saem desta entrega (MVP gratuito, decisão do Joel). Oferta do dia 14 e card do dia 21: a confirmar.

## 2. W0 e W1, a base em 7 dias (dia a dia)

**Stack da base** (homeserver com Coolify, Docker Compose):
- **Evolution API** (conexão WhatsApp não oficial) + Redis.
- **API em Python (FastAPI)** para o webhook interno e **worker Procrastinate** para o agendador (ADR 0010; a fila mora no Postgres, sem broker). **ORM e migrações: SQLAlchemy 2 + Alembic.**
- **PostgreSQL no Supabase** (ADR 0009), fora do homeserver; a aplicação só depende de uma URL de conexão. A fila usa conexão direta ou o pooler em modo sessão. Cópia extra a cada 6 h para R2/B2 [verificar plano do Supabase] (sem dado de saúde nesta fase).
- **LLM:** GPT-6 Luna via OpenRouter, com Gemma 4 de reserva, saída em JSON validada com Pydantic (ADR 0011). **Transcrição:** Groq `whisper-large-v3-turbo`, com Cloudflare Workers AI de reserva; áudio em memória e descartado (ADR 0012). O ADR 0012 cita relato, não confirmado, de redução do plano gratuito do Groq em 14/12 [verificar].
- **Observabilidade:** Grafana, com logs estruturados sem dado pessoal (ADR 0013).
- **Sem painel Next.js na base:** configuração e flags por variável de ambiente ou tabela SQL; a base só tem API e worker. O painel do ADR 0014 vem em janeiro.
- **Cloudflare Tunnel** só para landing (e, depois, ranking e painel); o WhatsApp não precisa de webhook público.

**Pergunta com opções (aprovado em 11/12/2026):** o padrão no canal não oficial é **enquete** do WhatsApp (`sendPoll`), com resposta numerada ("1 Fiz · 2 Adiar 15 min · 3 Hoje não") como **reserva**, que sempre é aceita. A resposta é interpretada por código, sem IA. Botões interativos continuam instáveis na conexão não oficial [verificar] e ficam para a API oficial. Se o teste do voto da enquete falhar (W0), a numeração vira o padrão sem mudar o domínio.

**Caminho crítico (depende do Joel):** Coolify pronto → chip pareado e aquecido → eco → teste do voto da enquete → `perguntar` → lembrete de 3 toques → go-live.
**Em paralelo (não bloqueia o go-live):** Supabase e `DATABASE_URL`; chaves OpenRouter e Groq; termo de uso e aviso de privacidade com a transferência internacional (ADRs 0011 e 0012); restauração de backup testada; landing e túnel até 24/12; VPS reserva até 26/12.

| Dia | Entregas | Joel | Claude |
|---|---|---|---|
| **Sex 11/12** (W0) | Decisões fechadas; plano em ondas; início do ADR de arquitetura Python | **[crítico]** Preparar o Coolify (projeto `tehia`, recurso Compose) e o domínio; chip comprado e celular separado | Este plano; ADR de arquitetura e spec da base (rascunho); checklist de contas |
| **Sáb 12/12** (W0) | Compose no ar no Coolify; **[crítico]** Evolution com chip **pareado por QR**; **eco** "oi → oi" | **[crítico]** Parear o chip e iniciar o aquecimento (conversas normais); criar projeto no Supabase e passar a `DATABASE_URL` | `docker-compose.yml`, esqueleto da API e do worker, guia do Coolify; adaptador de eco; teste da Luna e da Gemma com frases em português |
| **Dom 13/12** (W0→W1) | **[crítico]** **Teste do voto da enquete** (task 2.1): enviar enquete a um número de teste, registrar payload e atraso; ADR e spec aceitos; modelo Alembic inicial | **[crítico]** Votar na enquete de teste e devolver o resultado; aceitar ADR e spec; chaves OpenRouter e Groq | Script do teste da enquete; nota com o payload real; ADR e spec finais; migração inicial (usuarios, eventos, custos) |
| **Seg 14/12** (W1) | Banco criado (Alembic); **crise fixa** (CVV 188, SAMU 192) por palavras-chave; **onboarding** (aviso de protótipo, consentimento, nome, horário do check-in); APAGAR, PAUSAR, VOLTAR, AJUDA | Testar no próprio celular; continuar o aquecimento; começar termo de uso e aviso de privacidade | Código de crise, onboarding e comandos; textos da Tehia |
| **Ter 15/12** (W1) | **[crítico]** `perguntar` (enquete + número de reserva) e interpretador de resposta; **captura** texto e áudio → transcrição → LLM → lista confirmada; teto de tamanho e custo por chamada | Testar com 3 amigos próximos (concierge começa); testar o áudio | `perguntar` na porta do canal; adaptador `sendPoll` e leitura do voto; prompts com saída JSON; fluxo de captura |
| **Qua 16/12** (W1) | **[crítico]** **Agendador:** tarefas do Procrastinate por lembrete, canceláveis por chave; **3 toques** (19h, +30 min, +1 h) sobre `perguntar`; **teto inteligente**; **recuperação de atrasos**; **check-in da manhã** | **[crítico]** Testar lembretes reais por 24 h | Worker e regras de escalonamento; recuperação de atrasos até 2 h; tabela de eventos para métricas |
| **Qui 17/12** (W1) | **Go-live da base** com 10 pessoas; backup restaurado; monitor externo com alerta; número reserva aquecido | **[crítico]** Convidar os 10 e operar; testar a restauração do backup; configurar o monitor; landing e túnel (até 24/12) | Roteiro de convite e FAQ; checklist de estabilidade; consultas de monitoramento. Início da W2 no mesmo dia |

Sobra pouca folga: a W1 tem 5 dias úteis de fato, e o dia 13/12 divide W0 e W1 [I]. Se o teste do enquete atrasar, a reserva numérica segue como padrão e o go-live não muda.

**Fora da base (de propósito):** Google Agenda (vai para F5), remédio, humor, relatório ao psicólogo, aliado, pagamento automático e painel completo (o Next.js do ADR 0014 vem em janeiro). **(aprovado em 11/12/2026)** cards compartilháveis e a página de ranking deixaram esta lista e entram nas ondas P1 e P2; "Wrapped" na forma de card do dia 7 e do dia 21.

**Modelo de dados mínimo (só o que a W1 usa):** `usuarios` (telefone, nome, fuso, horario_checkin, status, consentiu_em), `tarefas` (texto, origem texto/áudio, status), `lembretes` (tarefa, quando, toque 1–3, status), `eventos` (tipo, quando: enviado, respondido, fiz, adiou, hoje_nao, apagar), `custos` (chamadas de LLM e transcrição), `config` (flags e parâmetros, no lugar do painel). **(aprovado em 11/12/2026)** `perguntas` (id, usuário, id da mensagem no canal, opções, criada_em, expira_em, respondida_em), necessária ao `perguntar`. Sem guardar áudio: transcreve e descarta. A tabela `metas` (até 3 metas de 2027) depende da pergunta em aberto da seção 9.
Tabelas das ondas seguintes, só citadas: **W2** `pontos_eventos`, `dias`, `sequencias`, `turmas`, `fila_espera`, `convites`; **P2** `guildas`, `membros`, apelidos; **P3** `planos`; **P1** a bateria fica em `dias` (campo opcional).

## 3. W2, P0 enxuta e beta fechado (17–20/12)
- Entram **(aprovado em 11/12/2026)**: peso das tarefas (1/3/5), pontos e meta sugerida pelo histórico (sem bateria), `fechar_dia` às 23h55, **resumo noturno** de 3 linhas (feito, fica para amanhã, dia do Desafio), **coringa semanal + resgate por tarefa**, turma com vagas, fila de espera e lotes de onboarding, captura de mensagem encaminhada (sempre confirmada antes de salvar).
- **Sequência:** a "5 de 7" é substituída por coringa + resgate **(aprovado em 11/12/2026)**.
- **Resumo:** o resumo noturno substitui o resumo de domingo **(aprovado em 11/12/2026)**; o resumo de domingo da etapa anterior deixa de ser entrega da base. O domingo à noite pode trazer o ranking só a partir da P2.
- Ampliar de 10 para 20–30 pessoas, em lotes de até 10 por dia [I: o número vem da 17/12 a 20/12, 4 dias].
- Ensaio acelerado (1 dia = 1 hora) com o relatório de eventos (task 10.1 da mudança).
- Ajustar o tom com o retorno do **form de pesquisa de campo** e de 3 a 5 psicólogos.
- Medir: taxa de resposta ao 1º toque, % "Hoje não", horas de suporte, custo por ativo por dia.
- Corrigir os 5 maiores atritos. **Congelamento em 20/12 só para o que entra no dia 1 (02/01)**; o que vem depois (cards, guildas, oferta, bateria) entra atrás de flag, sem exigir novo deploy da base.

## 4. W3, campanha e inscrições (21/12–01/01)
- Só correções na base.
- Até 24/12: **cutucada de convite** com código atrás de flag **(aprovado em 11/12/2026)**; se não ficar pronta, link `wa.me` fixo. Landing com inscrição e 6 vídeos "tela do WhatsApp" com a Tehia.
- **Antes de 26/12:** VPS reserva frio cadastrado no Coolify (plano B de `deploy_homeserver_coolify.md`).
- **26/12: abre a inscrição** "Chama a Tehia: Desafio 21 dias de 2027".
- A inscrição só junta nome e WhatsApp; a pessoa manda a primeira mensagem (opt-in). Onboarding em lotes de até 30 por dia.
- 24–25/12 e 31/12–01/01: só monitoramento.
- Teto de **150 pessoas na turma 1** (vagas limitadas, verdadeiro), com fila de espera.

## 5. Desafio 21 dias (02–22/01)
- Dia 1: escolher as metas de 2027 e quebrar em ações da semana (ver pergunta em aberto sobre meta de 2027 vs meta diária de pontos).
- Diário: check-in da manhã, lembretes, captura, resumo noturno.
- **Dia 7 (P1, até 07/01):** card do dia 7 e bateria do dia atrás de flag. **(aprovado em 11/12/2026.)**
- **Guildas e ranking (P2, liberação em 09/01).** **(aprovado em 11/12/2026.)**
- **Dia 14 (P3): oferta paga por Pix**, enviada em 15/01 (A/B R$19,90 x R$29,90; anual parcelado como âncora; ver pendências sobre o preço de fundador). Decisão: conversão ≥ 10% segue; 5–10% repete com público de psicólogos; < 5% revê proposta ou preço. Card do dia 21 e regras de planos **(aprovado em 11/12/2026)**; a política de planos só vale depois de 22/01, pois no Desafio todos usam o completo.
- Medir: D7, D14, % de lembretes respondidos, custo por ativo, conversão ≥ 10%.
- Ao fim: **[a revisar]** apagar os dados da fase, como prometido no termo, ou migrar só quem consentir para a versão oficial. Ver pendências: o Joel quer decidir se mantém dados após 22/01 com consentimento, o que contradiz esta regra.

## 6. F5, transição para a versão oficial (05–31/01, em paralelo)
- Abrir a verificação do Meta Business e o número oficial; aprovar templates.
- Parecer jurídico (LGPD, termos do WhatsApp contra IA, Anvisa) e RIPD.
- Evoluir o núcleo Python (monólito modular por agregados, ADRs 0002 a 0008, no PostgreSQL do ADR 0009) com o modelo de dados definitivo e trocar o adaptador de canal pela API oficial; PWA de reserva. Confirmar a região do banco (São Paulo) por causa da LGPD [verificar].
- Iniciar a verificação do Google para a Agenda.
- Recrutar 8–15 psicólogos para o piloto clínico (fase com remédio, humor e relatório).
- O painel Next.js (ADR 0014) entra em janeiro, junto com esta fase [I].

## 7. Custos da W0 ao Desafio [I]
Servidor: o homeserver do Joel (sem mensalidade); nobreak ~R$500–900 se ainda não houver [I]; VPS reserva frio ~R$30–50/mês só a partir de 26/12 [I]; domínio ~R$40/ano; chip ~R$20–40; Supabase [verificar plano; o gratuito pode bastar no piloto]; LLM + transcrição ~R$1–2 por usuário ativo/mês (ADRs 0011 e 0012 estimam bem menos: ~US$ 0,90/mês do LLM com 100 usuários e US$ 8/mês de transcrição com 2.000); sem mensalidade de WhatsApp. Total estimado até o fim do Desafio, sem o nobreak: **R$200–500**, mais o tempo do Joel. A geração de cards (Pillow, no servidor) não altera o custo [I].

## 8. Riscos
| Risco | Plano |
|---|---|
| Joel sem tempo para programar | O Claude Code escreve o código no repositório; Joel revisa, faz o deploy pelo Coolify e testa. Caminho crítico do Joel marcado na seção 2 |
| Prazo apertado: base ainda sem código e go-live em 17/12 | Ondas; o primeiro corte da W2 é a bateria (já na P1), o segundo é a enquete (fica a numeração); o que passar do congelamento entra atrás de flag |
| Voto da enquete não chega ou atrasa na Evolution | Teste na W0; reserva numérica sempre aceita |
| Banimento do número com o pico viral | Teto de 150, lotes, só opt-in, cutucada enviada pelo usuário, número reserva aquecido |
| Queda de luz ou internet em casa | Nobreak, internet reserva, recuperação de atrasos, monitor externo e VPS reserva frio (ver deploy_homeserver_coolify.md) |
| Conexão não oficial cai | Alerta automático; reconectar por QR; número reserva |
| Áudio com transcrição ruim | Sempre confirmar a lista antes de salvar |
| IA erra data de mensagem encaminhada | Data absoluta na confirmação; nada é salvo sem confirmação |
| Custo de LLM fugir | Limite por usuário por dia e registro de custo por chamada |
| Dado de saúde aparecer | A Tehia não pergunta diagnóstico, remédio nem humor e não registra; se a pessoa contar, responde de forma neutra. A bateria do dia não é dado de saúde (percepção do usuário, opcional, dado comum) |
| Sem painel até janeiro | Flags por variável de ambiente ou tabela SQL; desligar flag é o rollback |

## 9. Pendências de decisão do Joel
- **Decididos pelo Joel em 11/12/2026:** (a) manter os dados após 22/01 **com consentimento** (substitui "apagar os dados da fase" da seção 5, que precisa ser reescrita, e o termo de uso deve refletir isso); (b) branches `router/portal-*` ficam congeladas; (c) o "indique um amigo" continua, como cutucada de convite; (d) o chip já está pronto, então o pareamento do QR segue o caminho crítico.
- **Em aberto:** oferta A/B R$19,90 x R$29,90 desta etapa vs preço de fundador da proposta (dia 14 e card do dia 21); metas de 2027 do onboarding vs meta diária de pontos; banco da Evolution.
- **Antigas pendências, já respondidas (manter só como histórico):**
- **Dados após 22/01:** manter com consentimento? Isso contradiz "apagar os dados da fase" da seção 5, marcada **[a revisar]** (e o termo de uso, a escrever, precisa refletir a regra final).
- **Metas de 2027 do onboarding vs meta diária de pontos** **(aprovado em 11/12/2026)**: o onboarding pede até 3 metas de 2027; a mudança acrescenta uma meta diária de pontos. São a mesma coisa, coexistem ou uma substitui a outra? Em aberto.
- **Branches `router/portal-*`:** ficam congeladas? (A mudança descarta o portal Next.js para esta fase.)
- **Chip pareado:** o chip já foi comprado e está pareado? É o primeiro item do caminho crítico.
- **Oferta:** A/B R$19,90 x R$29,90 desta etapa vs preço de fundador da proposta (dia 14 e card do dia 21).
- **"Indique um amigo":** só existia na etapa 7, que foi removida; manter como cutucada de convite **(aprovado em 11/12/2026)** ou descartar?
