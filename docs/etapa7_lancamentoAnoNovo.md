# Projeto TDH: Etapa 7, lançamento antes do Ano Novo

_Escrito em 07/12/2026. Substitui o cronograma de 16 semanas do etapa5_briefingMVP.md para dezembro e janeiro. O restante do briefing (vertentes, métricas, riscos) continua valendo. Nome da assistente: **Téia** (marca em construção em outra frente). Legenda: [I] = inferência, [verificar] = confirmar._

## 1. A decisão em uma frase
Colocar a Téia no ar em **teste fechado até 21/12** e abrir as inscrições públicas do **"Desafio 21 dias de 2027 com a Téia" em 26/12**, com início em **02/01/2027**, usando WhatsApp não oficial, no máximo 100 a 150 pessoas e **nenhum dado de saúde**.

Por que assim:
- A janela de promessas de Ano Novo é **26/12 a ~15/01**. Entre 24/12 e 01/01 as pessoas respondem pouco [I]; o pico de "agora vai" é a primeira semana de janeiro. Então: inscrever no fim do ano, começar dia 2.
- Em 3 semanas só cabe o degrau **concierge + no-code**. A API oficial (verificação do Meta Business, número, templates), o parecer jurídico e a verificação do Google não ficam prontos até lá.
- Sem dado de saúde, o WhatsApp não oficial é aceitável para validar (decisão já tomada pelo Joel na Fase 1). O público é "adultos que querem tirar as metas de 2027 do papel", com tom pensado para TDAH, mas **sem perguntar diagnóstico nem remédio**.

## 2. Cronograma semana a semana

| Semana | Datas | Objetivo | Entregas | Quem |
|---|---|---|---|---|
| 1 | 07–13/12 | Base pronta e concierge rodando | Chip e número novos; WhatsApp Business no celular; roteiros de conversa da Téia; planilha de usuários e tarefas; landing com lista de espera (Carrd/Tally); termo de uso e aviso de protótipo; 10 conhecidos no concierge a partir de 10/12 | Joel (número, recrutamento, operar concierge); Claude (roteiros, termos, landing, planilha) |
| 2 | 14–20/12 | Automação no-code + aprender o tom | Evolution API em VPS + n8n + banco (Supabase/Postgres); fluxos: onboarding, check-in da manhã, lembrete em 3 toques com botões/respostas numeradas, brain dump por áudio (transcrição + LLM), "quebra isso", resumo semanal; concierge com 20 pessoas | Joel (VPS, contas de API, testes); Claude (especificação dos fluxos e prompts) |
| 3 | 21–27/12 | Beta técnico e campanha | 30–50 pessoas no bot automatizado; correções; teto de mensagens; vídeos "tela do WhatsApp"; **26/12: abre a inscrição do Desafio** | Joel (gravar vídeos, divulgar); Claude (roteiro da campanha, textos) |
| 4 | 28/12–03/01 | Inscrição e largada | Meta: 100–150 inscritos; onboarding em lotes de 30 por dia para não chamar atenção do WhatsApp; **02/01: começa o Desafio** | Joel (divulgação, suporte) |
| 5–7 | 04–24/01 | Medir | D7, D14, % de lembretes respondidos, custo, horas de suporte; dia 14 a 21: oferta paga por Pix | Joel |
| Paralelo jan | 05–31/01 | Preparar a Fase 2 | Abrir verificação do Meta Business e do Google, parecer jurídico, recrutar psicólogos para o piloto clínico | Joel + advogado |

## 3. Escopo mínimo que cabe

**Entra (dezembro):**
- Onboarding com consentimento simples e aviso "protótipo, não é serviço de saúde nem de emergência".
- Check-in da manhã com o plano do dia (1 mensagem por dia).
- Lembrete escalonado em até 3 toques com Fiz / Adiar / Hoje não.
- Brain dump por áudio que vira lista confirmada.
- "Quebra isso" em passos.
- Sequência sem culpa ("5 de 7") e resumo de domingo.
- Comandos APAGAR, PAUSAR, VOLTAR e protocolo fixo de crise (CVV 188 / SAMU 192), sem IA.
- Metas do Ano Novo: escolher até 3 metas no onboarding e quebrar cada uma em ações da semana (é o gancho da campanha).

**Fica para janeiro ou depois (cortes):**
- **Google Agenda:** mantida no MVP por decisão do Joel, mas a verificação do Google não fica pronta em dezembro. No Desafio, a pessoa manda os compromissos por mensagem ou áudio e a Téia avisa a hora de sair. A integração entra na Fase 2.
- Check-in de medicação e de humor (dado de saúde: só com API oficial e parecer).
- Relatório ao psicólogo e painel do profissional.
- Aliado familiar e Wrapped (V2).
- Pagamento integrado (no Desafio, Pix manual no dia 14 a 21).
- Vertente de concurseiros: não lançar em paralelo. Concurseiros entram no Desafio como público, com o mesmo produto ("metas de estudo de 2027").

## 4. O que depende do Joel
1. **Hoje/amanhã:** comprar um chip novo e um celular reserva (ou usar um antigo) só para a Téia. Número pessoal nunca.
2. **Até 10/12:** criar conta de WhatsApp Business no chip, com foto e nome "Téia" (provisório até a marca sair).
3. **Até 12/12:** listar 20 conhecidos para o concierge (de preferência adultos que se dizem desorganizados ou com TDAH, sem perguntar diagnóstico).
4. **Até 14/12:** VPS (~R$50/mês), conta de API de LLM e de transcrição, domínio (o registro.br vai junto com a checagem da marca).
5. **Tempo:** cerca de 3–4 h por dia em dezembro para operar o concierge e testar. Em 24–25/12 e 31/12–01/01, só checagem rápida.
6. **Pix:** conta para receber (MEI resolve no começo [verificar enquadramento de atividade com contador]).
7. **3 a 5 psicólogos** para dar retorno sobre o tom (não para indicar pacientes ainda).

## 5. Campanha de Ano Novo
- **Conceito:** "Chama a Téia" (slogan proposto pelo Joel). A Téia é a teia que segura as pontas soltas das suas metas.
- **Oferta:** "Desafio 21 dias de 2027 com a Téia: suas metas no WhatsApp, lembradas e cobradas com carinho. Grátis até 21/01. Vagas limitadas." (Vagas limitadas é verdade: o teto é o número não oficial.)
- **Mensagem-chave:** "Promessa de Ano Novo morre na segunda semana. A Téia te lembra na terceira."
- **Peças:** 6 vídeos curtos "tela do WhatsApp" (áudio virando lista; lembrete que insiste; "hoje não" sem culpa); 1 post-carrossel "por que as metas morrem em janeiro"; 1 mensagem pronta para o Joel mandar a amigos e grupos.
- **Canais:** rede do Joel, grupos de WhatsApp, Instagram/TikTok orgânico, 3–5 criadores pequenos convidados a usar de graça (sem post pago). **Sem mídia paga e sem Meta Ads** com número não oficial.
- **Frases seguras:** "organiza suas metas", "lembra e insiste com carinho", "feito pensando em quem tem TDAH". **Nunca:** "trata TDAH", "melhora o foco", "substitui remédio".
- **Indique um amigo:** quem trouxer alguém ganha 1 mês grátis depois do Desafio.

## 6. Riscos do prazo e como reduzir
| Risco | Mitigação |
|---|---|
| Banimento do número no pico de inscrições | Onboarding em lotes de até 30/dia; só opt-in (a pessoa manda a primeira mensagem); número reserva aquecido; lista de e-mail para avisar; teto de 150 pessoas |
| Bot quebrar no feriado | Concierge como reserva: Joel assume manualmente; fluxos simples |
| Dado de saúde aparecer na conversa | Onboarding não pergunta; se a pessoa contar, a Téia não registra nem comenta; apagar tudo ao fim da fase |
| Pouca resposta entre 24/12 e 01/01 | Só inscrição nesse período; o Desafio começa em 02/01 |
| Joel sobrecarregado | Teto de 150; respostas prontas; suporte só em horários fixos |
| Termos do WhatsApp contra IA | Fase curta e pequena; plano B (PWA) entra em janeiro |

## 7. Decisões abertas, com recomendação para o novo prazo
1. **Conversão mínima: 10%.** Medida na oferta paga do fim do Desafio (dia 14 a 21). Como o público de Ano Novo é mais curioso do que comprometido, 10% é exigente e por isso é um bom filtro. Abaixo de 5%: rever proposta ou preço; entre 5% e 10%: repetir com público de psicólogos; acima de 10%: seguir para a Fase 2.
2. **Código ou n8n: n8n em dezembro, descartável.** Com 3 semanas, n8n + Evolution é o único caminho que cabe. Isso inverte a recomendação da arquitetura, que preferia código desde o início, por causa do prazo. Regra: nada de dado de saúde no n8n, e em janeiro o núcleo é reescrito em código (motor_arquitetura.md) para a API oficial, aproveitando os aprendizados e os prompts.

## 8. Próximas 7 ações (esta semana)
1. Joel: chip e celular da Téia (07–08/12).
2. Claude: roteiros completos das conversas da Téia para o concierge (08/12).
3. Claude: termo de uso curto e aviso de protótipo (09/12).
4. Joel: lista de 20 conhecidos e convite (até 10/12).
5. Claude: landing de lista de espera e planilha do concierge (10/12).
6. Joel: começar o concierge com os primeiros 10 (10–11/12).
7. Claude: especificação dos fluxos no n8n + Evolution e prompts (12/12).
