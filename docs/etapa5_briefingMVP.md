# Projeto TDH: Etapa 5, briefing do MVP

> **Atualização 07/12/2026:** o Joel decidiu lançar antes do Ano Novo. Para dezembro e janeiro, vale o cronograma de `etapa7_lancamentoAnoNovo.md` (teste fechado até 21/12, inscrições do Desafio em 26/12, início em 02/01). O nome da assistente passa a ser Téia.

_Compilado em 07/12/2026. Somente planejamento: nada será desenvolvido nesta etapa. Base: projetoTDH.md (etapas 1, 2 e 4), etapa3_planoMVP.md (seções 1 a 13) e pesquisa/racional_vertentes.md, vertente_1.md, vertente_4.md e vertente_5.md. Legenda: **[I]** = inferência; **[verificar]** = não confirmado em fonte; **[premissa]** = número estimado a validar. Números marcados como **[premissa nova]** não existem nos documentos anteriores e foram propostos aqui._

---

## 1. Resumo de uma página

**Problema.** Adultos com TDAH perdem prazos, compromissos e a própria medicação porque a falha está em lembrar e começar, não em saber o que fazer. Os apps existentes pedem justamente o que esse público tem dificuldade de fazer: abrir o app, manter a lista e voltar depois de falhar. A retenção de apps de saúde mental em 30 dias fica em ~3,3% (Baumel 2019). No Brasil, quem tem diagnóstico já paga tratamento do próprio bolso (Venvanse R$200–400/mês, terapia R$400–1.000/mês), mas ninguém acompanha o paciente entre as sessões.

**Solução.** Uma secretária no WhatsApp ("Tê"), sem app e sem cadastro, que captura tarefas por texto ou áudio, lembra com insistência gentil (até 3 toques com botões Fiz / Adiar / Hoje não), quebra tarefas em passos, faz check-ins opcionais de medicação e humor, mantém uma sequência sem culpa, avisa a hora de sair com base no Google Agenda e, com consentimento, envia um relatório semanal descritivo ao psicólogo. O mesmo motor ("profissional configura, bot acompanha, profissional recebe relatório") serve a outras vertentes com outra vitrine.

**Público do piloto.**
- Produto principal (fase 3): 60–100 adultos com TDAH, metade indicados por 8–15 psicólogos/TOs parceiros e metade vindos de comunidades; cliente-alvo é o adulto recém-diagnosticado, classe B, que paga tratamento particular.
- Produto de entrada (fases 1 e 2, ver seção 2): 3–5 mentores autônomos de concurso e até 100 alunos adultos, sem dado de saúde.

**Hipóteses principais (da etapa 3).** H1 lembretes geram uso recorrente sem virar ruído; H2 D30 ≥ 30%; H3 quem tem clínico vinculado retém ≥ 10 p.p. a mais; H4 clínicos abrem ≥ 60% dos relatórios; H5 ≥ 20% dos que terminam o trial de 14 dias pagam (mínimo aceitável 10%); H6 custo ≤ R$6 por ativo/mês; H7 ≥ 40% reativam após 3+ dias parados. Hipótese nova da vertente: H8 ao menos metade dos mentores paga o 2º mês.

**Métrica norte.** Semanas ativas com pelo menos 1 tarefa concluída por usuário.

**O que é sucesso em 90 dias (até ~07/03/2027, semana 13) [premissa nova]:**
1. Parecer jurídico entregue e sem impedimento para o piloto clínico (termos da Meta sobre IA, SaMD, CFP/CFM, LGPD).
2. Número oficial verificado na Meta e app do Google Agenda em verificação ou aprovado.
3. Fase 2 (mentores) encerrada com custo real por ativo medido e pelo menos 2 mentores pagando o 2º mês.
4. Piloto clínico rodando com pelo menos 40 pacientes ativos e 8 psicólogos, com a primeira leitura de D30 e de conversão do trial na primeira coorte.
5. Zero incidente grave de segurança do paciente mal conduzido e zero vazamento de dados.

---

## 2. Qual produto atacar primeiro

### 2.1 As três opções
- **A. TDAH B2C via psicólogos.** O produto principal: paciente paga (trial de 14 dias, A/B R$19,90 x R$29,90), psicólogo usa grátis e é o canal (vertente 5, nota 8/10).
- **B. Vertente lateral sem dado de saúde: concurseiros via mentores autônomos.** Mentor paga por turma (ex.: R$99/mês até 15 alunos [I]) e repassa como parte da mentoria (vertente 4, nota 7/10).
- **C. Fitness.** Personal de consultoria online e assessorias de corrida pagam por aluno (R$10/aluno/mês ou R$149 por desafio de 30 dias [I]) (vertente 1, nota 5/10).

### 2.2 Matriz de decisão

Notas de 1 a 5, sempre no sentido "maior é melhor" (em risco, custo e esforço, 5 significa risco menor, custo menor e esforço menor). Pesos e notas são julgamento do PM [I].

| Critério | Peso | A. TDAH via psicólogos | B. Concurseiros/mentores | C. Fitness |
|---|---|---|---|---|
| Velocidade até receita | 15% | 2: só cobra depois de jurídico, API oficial e 14 dias de trial (~semana 11) | 4: mentor paga desde o 1º dia; ciclo de venda curto | 3: personal decide rápido, mas o preço de mercado é baixo (R$40–100/mês ilimitado) |
| Risco regulatório | 15% | 1: dado de saúde (LGPD art. 11), RDC 657, CFP/CFM, crise | 4: sem dado de saúde; atenção a vestibulando menor (só 18+) | 5: sem promessa de tratar; só cuidar para não registrar lesão ou dor |
| Custo até o primeiro sinal | 10% | 2: jurídico R$8–20 mil antes de tocar paciente | 4: jurídico leve; fase 2 a ~R$110–130/mês | 3: jurídico leve, mas mais mensagens e foto/vídeo |
| Aprendizado para o motor | 20% | 5: aprende tudo, inclusive relatório clínico e consentimento | 4: melhor fit de motor (brain dump, quebra de tarefa, Fiz/Adiar, relatório ao mentor) | 3: valida entrega e custo; brain dump e quebra de tarefa quase não servem |
| Sinergia com TDAH | 25% | 5: é o próprio produto | 3: mesmo problema de função executiva e canal para TDAH não diagnosticado [I]; não prova retenção de TDAH | 1: pouco canal; risco de soar como "TDAH é falta de disciplina" |
| Esforço para fundador sozinho | 15% | 2: clínicos, pacientes, protocolo de crise e suporte sensível | 3: suporte B2B leve; sazonalidade por edital | 2: personal cobra suporte como cliente B2B; mercado lotado exige venda ativa |
| **Total ponderado** | 100% | **3,20** | **3,60** | **2,65** |

**Sensibilidade.** Se a sinergia com TDAH pesar 40% (e velocidade 10%, risco 10%, custo 5%), A passa a 3,70 e B a 3,45. Ou seja, A vence quando o único objetivo é aprender sobre TDAH, e B vence quando pesam prazo, risco e o fato de Joel estar sozinho. C perde em qualquer combinação razoável de pesos.

### 2.3 Recomendação

**Atacar primeiro a opção B (concurseiros via mentores autônomos), nas fases 1 e 2 (semanas 2 a 12), como produto de entrada sem dado de saúde. O TDAH via psicólogos (A) continua sendo o produto principal e entra na fase 3 (semana 9), assim que jurídico, API oficial e clínicos estiverem prontos. Fitness (C) fica para depois da decisão da semana 16.**

Justificativa:
1. **A fase 2 exige público sem dado de saúde, e TDAH não cumpre isso.** O plano usa API não oficial só para validação e sem dado de saúde. Mesmo com check-in de remédio e humor desligados, recrutar "adultos com TDAH" já faz o próprio diagnóstico virar dado de saúde (LGPD art. 5º, II) [I, confirmar no parecer]. Concurseiros adultos resolvem isso sem contorcionismo.
2. **B ocupa o tempo morto de A.** As semanas 1 a 8 de A são, de qualquer forma, de pré-requisitos (parecer, CNPJ, verificação Meta e Google, recrutamento de clínicos). B usa essa janela para testar o motor com gente real e cobrando.
3. **B força construir a parte que A também precisa.** "Profissional configura, acompanha e recebe relatório semanal" é a mesma peça do relatório ao clínico. Ela fica testada com mentor antes de ir ao psicólogo.
4. **B dá o primeiro sinal de disposição a pagar com receita real**, ainda que pequena (3–5 mentores x R$99 = R$300–500/mês [I]; não paga o projeto).
5. **B é canal para A.** Conteúdo-ponte "procrastinação ou TDAH?" (educativo, sem triagem diagnóstica) mede quantos alunos clicam e entram na lista do TDH.

O que se perde com essa escolha: o tom específico para TDAH só é testado na fase 3, e nudges genéricos para estudantes têm histórico de efeito nulo (Oreopoulos, NBER w25036). Por isso a leitura de B mede constância e custo, não aprovação em prova, e A ganha 15+ entrevistas de descoberta nas semanas 1 a 6.

Regras para não dividir o foco:
- Mesmo motor e mesmo número de código; só muda a vitrine (nome, textos, modelos de cronograma). Marca separada do TDH.
- Nenhuma funcionalidade exclusiva de B além de modelo de cronograma e registro rápido de "questões feitas". Nada de integração com Qconcursos, TEC etc.
- Teto de 5 mentores e 100 alunos. Sem venda ativa além disso.

### 2.4 Plano de contingência

| Gatilho | Ação |
|---|---|
| Menos de 2 mentores pagam o 2º mês, ou o suporte de B passa de 20% da semana do Joel | Congelar B (regra de corte da etapa 4). Encerrar a fase 2 com o que foi medido e antecipar o beta de A na API oficial assim que a Meta verificar o número. |
| Não aparecem 3 mentores até a semana 5 | Rodar a fase 2 com adultos "que se acham desorganizados", recrutados por conteúdo, sem perguntar diagnóstico nem saúde. Mesmo teto de 100 usuários. |
| Parecer jurídico vê impedimento para A (SaMD, CFP, ou termos da Meta para IA) | Adiar a fase 3, ajustar claims e escopo conforme o parecer e manter B rodando como produto principal temporário até a correção. |
| Meta muda a regra ou o Cade derruba a medida preventiva | Ligar o plano B de canal (página web instalável com push, SMS/RCS) para A e B; banco e fluxos já desacoplados do conector. |
| Menos de 8 psicólogos ativos até a semana 8 | Iniciar a fase 3 só com o braço de comunidade e tratar H3 como "não testada"; seguir recrutando clínicos até a semana 11. |

---

## 3. Etapas para colocar para rodar

Custos com base em etapa3_planoMVP.md (seções 8 e 12) e custos_MVP_WhatsApp.xlsx. Sem remuneração do fundador.

### Fase 0: pré-requisitos (semanas 1 a 5, em paralelo com as fases 1 e 2)
- **Objetivo:** remover os bloqueios legais e de plataforma antes de qualquer dado de saúde.
- **Entregáveis:**
  1. CNPJ ativo e conta bancária PJ (se ainda não houver) [verificar situação atual].
  2. Advogado de saúde digital/LGPD contratado; parecer escrito sobre: (a) se um assistente vertical de organização se enquadra na proibição a "provedores de IA" dos termos do WhatsApp Business de 15/01/2026 e qual a força da medida preventiva do Cade (mantida em 04/03/2026, inquérito em curso) [verificar]; (b) não enquadramento como SaMD (RDC 657/2022) e revisão de claims; (c) modelo de parceria com psicólogos (Res. CFP 9/2024, CFM); (d) LGPD e o uso de API não oficial na fase 2.
  3. Termos de Uso, Política de Privacidade, consentimentos separados (uso, dados de saúde, compartilhamento com clínico, pesquisa), RIPD inicial, DPO nomeado.
  4. Dois números: um para a fase 2 (não oficial, mais um reserva aquecido) e um limpo para a API oficial. Nunca usar o número oficial na API não oficial [I].
  5. Meta Business verificada e número registrado na Cloud API; templates de utilidade submetidos.
  6. Projeto no Google Cloud com escopo só de leitura de eventos, política de privacidade publicada e verificação do app iniciada (até 100 usuários de teste podem usar app não verificado [verificar]).
  7. Protocolo de crise escrito (CVV 188, SAMU 192) e revisado por psicólogo e advogado.
- **Duração:** 5 semanas (parecer e verificações podem demorar mais; o recesso de fim de ano cai nas semanas 3 e 4).
- **Custo:** jurídico R$8–20 mil; DPO R$2–4 mil (4 meses); verificação Meta e Google sem custo direto [verificar]; CNPJ, contador e chips não estão orçados nos documentos [verificar].
- **Critério de saída:** parecer entregue sem impedimento (ou com ajustes aceitos), número oficial verificado, termos e RIPD prontos. Sem isso, a fase 3 não começa.

### Fase 1: concierge / Mágico de Oz (semanas 2 a 4)
- **Objetivo:** aprender tom, frequência e o que o mentor quer ver no relatório, sem escrever código.
- **Entregáveis:** 2–3 mentores e 15–25 alunos adultos atendidos à mão por um número no app WhatsApp Business comum, com planilha e lembretes agendados manualmente; relatório semanal ao mentor feito à mão; roteiros conversacionais v1; lista de mudanças para o motor; 10 entrevistas com adultos com TDAH e 10 com psicólogos (descoberta de A, sem prestar serviço).
- **Duração:** 3 semanas.
- **Custo:** R$0–2 mil (etapa 3, caminho A), mais parte do orçamento de recrutamento.
- **Critério de saída:** pelo menos 60% dos alunos respondem lembretes na semana 2 [premissa nova]; pelo menos 2 mentores dizem que pagariam R$99/mês; roteiros e tom fechados.

### Fase 2: MVP técnico com API não oficial, só para validação sem dado de saúde (semanas 3 a 12)
- **Objetivo:** validar o motor automatizado (entrega, botões, escalonamento, relatório ao profissional), medir volume de mensagens e custo real, e testar se o mentor paga.
- **Entregáveis:** construção (semanas 3 a 5) com Evolution API auto-hospedada + n8n + Postgres + LLM barato + transcrição, conector desacoplado do banco e dos fluxos; operação (semanas 6 a 12) com 3–5 mentores pagantes e até 100 alunos adultos; painel interno de métricas; ao fim, migração do motor para a Cloud API oficial e exclusão dos dados da fase.
- **Salvaguardas (etapa 3, seção 12):** opt-in, até 100 usuários, sem dado de saúde, aviso de protótipo, número reserva, canal alternativo de aviso, apagar dados ao fim.
- **Duração:** 10 semanas (3 de construção e 7 de operação, cobrindo os 45 dias do teste da vertente 4).
- **Custo:** setup ~R$3,6 mil (60 h valoradas); R$110–130/mês de infraestrutura para 50–100 usuários; LLM e transcrição dentro dos R$0,3–1 mil do projeto; parte do freelancer (R$15–30 mil no projeto todo).
- **Critério de saída:** pelo menos 2 mentores (e metade deles) pagam o 2º mês; custo medido por ativo; motor estável (sem perda de lembretes em 2 semanas seguidas [premissa nova]). Gatilho de migração antecipada: passar de 100 usuários ou primeiro banimento.

### Fase 3: piloto com API oficial e clínicos (semanas 8 a 15)
- **Objetivo:** testar H1 a H7 com adultos com TDAH e psicólogos, agora com dados de saúde sob contrato.
- **Entregáveis:** motor na Meta Cloud API direta; DPAs com Meta, LLM, transcrição e nuvem; onboarding de 8–15 psicólogos (termo de parceria sem remuneração, guia de 1 página, códigos de vínculo); beta fechado com 10–15 pacientes na semana 9; piloto com 60–100 pacientes em coortes nas semanas 10 a 12; trial de 14 dias com A/B de preço R$19,90 x R$29,90 e Pix manual; relatório semanal ao clínico por link com expiração; medição de base e de saída (ASRS, WFIRS, AAQoL, com licenças a verificar); revisão de meio de piloto na semana 12.
- **Duração:** 8 semanas.
- **Custo:** tarifa Meta ~R$350/mês para ~100 ativos (~R$5,70 por ativo com 50 usuários); BSP e ferramentas R$1–3 mil; psicólogo consultor R$3–6 mil; recrutamento R$2–5 mil; restante do freelancer.
- **Critério de saída:** coortes completam pelo menos 30 dias até a semana 15 e o fim do trial foi oferecido a todos; dados suficientes para a decisão (pelo menos 40 pacientes com 30 dias de uso [premissa nova]).

### Fase 4: decisão go / pivot / kill (semana 16)
- **Objetivo:** decidir com os critérios escritos antes do piloto (seção 7), sem reinterpretar depois.
- **Entregáveis:** relatório de decisão com métricas por braço (com e sem clínico) e por preço; entrevistas finais com 10 pacientes e 5 psicólogos; decisão sobre B (manter como vertente ou congelar) e sobre C (testar ou não).
- **Duração:** 1 semana.
- **Custo:** horas do Joel; sem custo novo relevante.
- **Critério de saída:** uma das três decisões registrada por escrito: **Go** (construir caminho C de código enxuto, R$40–80 mil, e abrir beta pago); **Pivot** (repetir piloto ajustado, ou virar ferramenta B2B do terapeuta, ou B vira produto principal); **Kill** (parar e preservar aprendizado).

**Orçamento total do período:** ~R$37–80 mil (etapa 3, seção 8), com reserva de 15%. Receita esperada no período: pequena, de B (R$300–500/mês [I]) e das primeiras assinaturas de A a partir da semana 12.

---

## 4. Cronograma de 16 semanas

| Sem. | Início | Fase 0 (pré-requisitos) | Fase 1 / Fase 2 (B: mentores) | Fase 3 (A: TDAH) | Recrutamento e pesquisa |
|---|---|---|---|---|---|
| 1 | 07/12 | Advogado contratado; CNPJ; Meta Business; projeto Google | — | — | Landing com lista de espera; convites a psicólogos e mentores |
| 2 | 14/12 | Parecer em andamento; verificação Meta enviada | Concierge B começa (2–3 mentores, 15–25 alunos) | — | 5 entrevistas TDAH; 5 psicólogos |
| 3 | 21/12 | Termos, consentimentos, RIPD (recesso reduz ritmo) | Concierge B; freelancer inicia construção | — | Entrevistas (ritmo menor) |
| 4 | 28/12 | Protocolo de crise revisado | Concierge B termina; roteiros v1 | — | Lista de 30+ psicólogos qualificados |
| 5 | 04/01 | Parecer entregue (meta); verificação Google em curso | Construção + testes internos e de crise | — | 5 entrevistas TDAH; 5 psicólogos |
| 6 | 11/01 | DPAs negociados | **Fase 2 começa**: 3–5 mentores pagantes | — | Recrutar 8–15 psicólogos (termo de parceria) |
| 7 | 18/01 | Templates aprovados na Meta | Fase 2 operação | Migração do motor para Cloud API | Onboarding de clínicos |
| 8 | 25/01 | Checklist jurídico fechado | Fase 2 operação | Testes internos na API oficial | Triagem de pacientes da lista de espera |
| 9 | 01/02 | — | Fase 2 operação | **Beta fechado** 10–15 pacientes | Códigos de vínculo distribuídos |
| 10 | 08/02 | — | Fase 2: 2º mês dos mentores (cobrança) | **Piloto** coorte 1; trial e A/B de preço (Carnaval na semana) | Entrevista com mentores |
| 11 | 15/02 | — | Fase 2 operação | Coorte 2; fim do trial da coorte 1 | Entrevistas de saída do trial |
| 12 | 22/02 | — | **Fase 2 encerra**; decisão sobre B; dados apagados | Coorte 3; **revisão de meio de piloto** (D30 parcial, custo, crise) | — |
| 13 | 01/03 | — | (B segue na API oficial se aprovado) | Piloto; **marco de 90 dias** | Entrevistas de semana 4 com clínicos |
| 14 | 08/03 | — | — | Piloto; D30 coorte 1 e 2 | — |
| 15 | 15/03 | — | — | Piloto; medição de saída (ASRS, WFIRS, AAQoL) | Entrevistas finais |
| 16 | 22/03 | — | — | **Fase 4: decisão go/pivot/kill** | Relatório de decisão |

```mermaid
gantt
    title TDH: 16 semanas até a decisão
    dateFormat YYYY-MM-DD
    axisFormat %d/%m

    section Fase 0 - Pré-requisitos
    Advogado, CNPJ, números            :f0a, 2026-12-07, 14d
    Parecer IA/SaMD/CFP/LGPD           :f0b, 2026-12-07, 35d
    Verificação Meta Business          :f0c, 2026-12-07, 49d
    Verificação Google (agenda)        :f0d, 2026-12-07, 63d
    Termos, RIPD, protocolo de crise   :f0e, 2026-12-21, 21d

    section Fase 1 - Concierge (B)
    Concierge com mentores             :f1, 2026-12-14, 21d

    section Fase 2 - API não oficial (B)
    Construção do motor                :f2a, 2026-12-21, 21d
    Operação com mentores e alunos     :f2b, 2027-01-11, 49d
    Decisão sobre B e exclusão de dados :milestone, m2, 2027-02-26, 0d

    section Fase 3 - Piloto oficial (A)
    Migração para Cloud API            :f3a, 2027-01-18, 14d
    Recrutamento de psicólogos         :f3r, 2026-12-07, 70d
    Beta fechado                       :f3b, 2027-02-01, 7d
    Piloto 60-100 pacientes            :f3c, 2027-02-08, 49d
    Revisão de meio de piloto          :milestone, m3, 2027-02-26, 0d

    section Fase 4 - Decisão
    Marco de 90 dias                   :milestone, m90, 2027-03-07, 0d
    Relatório e decisão                :f4, 2027-03-22, 7d
```

---

## 5. Escopo do MVP consolidado

### 5.1 Dentro (decisões já tomadas)
| # | Item | Origem | Observação |
|---|---|---|---|
| 1 | Onboarding conversacional com consentimento LGPD granular e verificação 18+ | Etapa 3, 3.1 | — |
| 2 | Captura por texto e áudio (brain dump), confirmada com botões | Etapa 3, 3.1 | Áudio descartado após transcrever |
| 3 | Lembretes escalonados (até 3 toques), Fiz / Adiar / Hoje não | Etapa 3, 3.1 | Com teto inteligente: sem resposta em 2 lembretes seguidos, reduz o ritmo (13.3) |
| 4 | Quebra de tarefa com IA | Etapa 3, 3.1 | Só tarefas práticas; nada clínico |
| 5 | Check-in de medicação (Sim / Não / Esqueci) | Etapa 3, 3.1 | Só na fase 3; desligado na fase 2 |
| 6 | Check-in de humor (1–5) | Etapa 3, 3.1 | Só na fase 3; opcional |
| 7 | Sequência sem culpa ("5 de 7") e reentrada sem culpa | Etapa 3, 3.1 | — |
| 8 | Resumo semanal ao usuário e relatório semanal ao profissional | Etapa 3, 3.1 | Clínico (A) ou mentor (B); link com expiração; só descritivo |
| 9 | Comandos PAUSAR, PARAR, MEUS DADOS, APAGAR, AJUDA, VOLTAR | Etapa 3, 3.1 | Cancelamento por uma mensagem |
| 10 | Protocolo fixo de crise sem IA (CVV 188, SAMU 192) | Etapa 3, 3.1 | Revisão humana; sem monitoramento 24h |
| 11 | Google Agenda só leitura, com aviso de hora de sair | Decisão do Joel, 07/12 (13.5) | Verificação Google começa na semana 1 |
| 12 | Página web mínima por link (resumo do clínico, histórico do paciente) | Etapa 4, 4.1 e 13.1 | Mede-se o clique; se > 30% abrirem por semana, plataforma vira V2 |
| 13 | Trial de 14 dias, A/B R$19,90 x R$29,90, Pix manual, plano anual parcelado | Etapa 2 e 13.6 | Aviso antes do fim do trial; despedida sem culpa |
| 14 | Configuração por profissional (código de vínculo, modelos de rotina) | Etapa 4, 4.6 [I] | Peça comum a A e B |
| 15 | Vitrine B: modelo de cronograma de estudo, registro de "questões feitas", contagem até a prova | Vertente 4 | Só textos e modelos; sem integrações |

### 5.2 Em aberto (decidir até a semana 5)
- **Aliado familiar já no MVP** (sugerido em 13.4, ainda não decidido): barato e com evidência indireta (+35% em idas à academia com amigo), mas aumenta consentimentos. Recomendação [I]: deixar para V2 e só medir interesse nas entrevistas.
- **Um check-in diário em vez de vários lembretes** (13.3): corta 50–70% das mensagens pagas. Recomendação [I]: testar como variante dentro do piloto, não como padrão.
- **Resumo pré-consulta** (13.4): V2, salvo se os psicólogos pedirem nas entrevistas.

### 5.3 Fora (V2 ou depois)
Rotinas cronometradas, body doubling, estimativa de tempo, metas semanais, Wrapped (salvo como página simples por link), painel web completo do clínico, microlições de TCC, pontos e recompensas, scan de lista, pagamento integrado, app próprio, menores de idade, nudging adaptativo com bandit, gamificação elaborada, integrações com plataformas de concurso, fitness, nutrição, fisioterapia, pais, RH, B2B corporativo, Wellhub, operadoras, farma e qualquer monetização de dados.

### 5.4 Nunca
Ajuste de dose, sugestão de diagnóstico, triagem diagnóstica, escalas com ponto de corte, IA conduzindo crise, gamificação punitiva, venda de dado individual, alegar que trata TDAH, melhora sintomas ou reduz medicação.

---

## 6. Plano de recrutamento

### 6.1 Psicólogos e TOs (para a fase 3)
- **Perfil:** psicólogos de TCC e neuropsicologia e terapeutas ocupacionais que atendem adultos com TDAH em consultório particular; preferência pelo psicólogo, que vê o paciente toda semana (13.4).
- **Fontes:** rede do psicólogo consultor; grupos de TCC e neuropsicologia; Instagram e LinkedIn de profissionais que publicam sobre TDAH adulto; associações e cursos de formação em TCC [verificar quais aceitam divulgação].
- **Oferta:** uso grátis durante o piloto e até o mês 9, relatório semanal do paciente, guia de 1 página. **Nenhuma** remuneração, comissão ou brinde ao profissional; benefício vai ao paciente (trial de 30 dias e 50% no 1º mês, conforme a etapa 2 [verificar se mantém no A/B de preço]).
- **Abordagem:** mensagem curta e pessoal, convite para 30 minutos de conversa sobre "como você acompanha a tarefa entre sessões".

### 6.2 Usuários
- **Braço com vínculo:** pacientes convidados pelos psicólogos parceiros com cartão/QR e código.
- **Braço sem vínculo:** landing com lista de espera e triagem (18+, diagnóstico autodeclarado ou confirmado, uso diário do WhatsApp, sem crise ativa); divulgação em perfis e comunidades de TDAH no Instagram/TikTok; brindes simbólicos a participantes, nunca dinheiro.
- **Vertente B:** mentores autônomos de concurso com 15–50 alunos (Instagram, Hotmart), só alunos adultos.

### 6.3 Funil esperado [I, todas as taxas são premissas novas]

| Funil | Etapa | Número |
|---|---|---|
| Psicólogos | Contatados | 60 |
| | Respondem (~40%) | 25 |
| | Entrevistados | 15 |
| | Aceitam a parceria | 10 |
| | Indicam ativamente | 8 |
| | Pacientes vinculados (4–6 por psicólogo) | 32–48 |
| Comunidade | Visitas à landing | 400 |
| | Inscritos na lista (~30%) | 120 |
| | Passam a triagem | 80 |
| | Iniciam onboarding | 50 |
| | Concluem onboarding | 40 |
| Mentores (B) | Abordados | 15 |
| | Conversas | 8 |
| | Pagam o 1º mês | 3–5 |
| | Alunos ativos | 45–100 (teto 100) |

Total esperado na fase 3: ~70–90 pacientes, dentro da faixa de 60–100 do plano.

### 6.4 Roteiros de entrevista (~30 minutos cada)

**Adulto com TDAH (descoberta, semanas 1 a 6)**
1. Me conte o último compromisso ou prazo que você perdeu. O que aconteceu antes?
2. O que você usa hoje para lembrar das coisas? O que já tentou e largou, e por quê?
3. Quando um app ou alarme te cobra, como você se sente? Em que momento vira chateação?
4. Quantas mensagens por dia de um "assistente" você aceitaria antes de silenciar?
5. Você toma remédio para TDAH? Esquece? Registraria isso num app? (só pergunta, sem coletar dado)
6. Você mostraria um resumo da sua semana ao seu psicólogo? O que nunca quereria que ele visse?
7. Quanto você gasta por mês com o tratamento hoje?
8. O que te faria pagar R$19,90 ou R$29,90 por mês por isso? E o que te faria cancelar?
9. Você usa Google Agenda? Perde a hora de sair para compromissos?
10. Se pudesse mudar uma coisa no seu dia, qual seria?

**Psicólogo / TO (semanas 1 a 8; base: as 12 perguntas de pesquisa/evidencias_clinicas.md)**
1. Como você passa e acompanha a tarefa de casa hoje? Quanto dela é cumprida?
2. Você já usa WhatsApp com pacientes? Com que regras (Res. CFP 9/2024)?
3. Que software de consultório você paga e quanto?
4. Um relatório semanal descritivo (check-ins, tarefas, humor autorrelatado) te ajudaria? O que precisa ter e o que não pode ter?
5. Quanto tempo você gastaria por semana lendo isso?
6. Que garantias de sigilo e dados você exigiria para indicar a um paciente?
7. Como você vê o risco de crise num bot? O que espera do protocolo?
8. Você indicaria a pacientes sem receber nada por isso? Para quais perfis?
9. Quanto pagaria por um painel com seus pacientes depois do piloto (referência R$99/mês)?
10. O estudo brasileiro FOCUS ADHD não mostrou ganho de adesão com app. O que faria você acreditar no nosso?

**Mentor de concurso (fase 1 e semana 10)**
1. Como você cobra a constância dos alunos hoje? Quanto tempo gasta nisso por semana?
2. O que faz um aluno desistir da mentoria?
3. O que você quer ver num relatório semanal do aluno?
4. Pagaria R$99/mês por até 15 alunos? Repassaria ao aluno?
5. O que te faria cancelar no 2º mês?
6. Você aceitaria que o aluno recebesse conteúdo educativo sobre procrastinação e TDAH?

---

## 7. Métricas e critérios de decisão

Os critérios abaixo devem ser assinados e datados por Joel antes da semana 9, para evitar ler os resultados com viés.

| Métrica | Definição | Seguir | Ajustar | Parar | Origem |
|---|---|---|---|---|---|
| D7 | % de usuários com pelo menos 1 interação respondida no 7º dia após o onboarding | ≥ 60% | 40–60% | < 40% | [premissa nova] |
| D30 | % ativos no 30º dia | ≥ 30% | 15–30% | < 15% | Etapa 3, H2 e seção 6 |
| Ativos semanais na semana 4 (métrica norte) | % com 1+ tarefa concluída na semana | ≥ 50% | 30–50% [premissa nova] | < 30% [premissa nova] | Etapa 3, H1 |
| % de lembretes respondidos em 2h | Lembretes com qualquer botão em até 2h ÷ lembretes enviados | ≥ 40% | 25–40% | < 25% | [premissa nova] |
| Conversão trial → pago | % dos que terminam os 14 dias e pagam o 1º mês, por braço de preço | ≥ 10% (meta 20%) | 2–10% | < 2% e clínicos sem interesse | H5 e seção 6 da etapa 3; a etapa 3 usa ≥ 5% para "seguir" e H5 aceita 10% como mínimo: proposta de harmonizar em 10% [premissa] |
| Custo por ativo/mês | (Meta + LLM + transcrição + infra) ÷ ativos | ≤ R$7 (meta R$6) | R$7–12 | > R$12 sem caminho de redução | Etapa 3, H6 e seção 6 |
| Horas de suporte | Horas do Joel em suporte ÷ horas da semana | ≤ 20% | 20–30% [premissa nova] | > 30% por 2 semanas [premissa nova] | Regra de corte da etapa 4 |
| Relatórios abertos pelo clínico | Aberturas ÷ relatórios enviados | ≥ 60% | 40–60% [premissa nova] | < 40% e clínicos não pagariam | Etapa 3, H4 |
| Diferença de D30 com vs. sem clínico | p.p. | ≥ 10 p.p. (sinal, não prova) | — | — | Etapa 3, H3 |
| Reativação | % que volta após 3+ dias parado | ≥ 40% | — | — | Etapa 3, H7 |
| Mentores (B) | % que paga o 2º mês | ≥ 50% e ≥ 2 mentores | — | < 2 mentores: congelar B | Etapa 4 e vertente 4 |
| Segurança | Incidentes graves mal conduzidos, vazamentos | 0 | — | Qualquer um: parada imediata | Etapa 3, seção 6 |

**Regra de decisão da fase 4:**
- **Go:** D30, ativos na semana 4, conversão e custo na coluna "Seguir", e nenhum critério na coluna "Parar".
- **Pivot / repetir:** qualquer métrica principal (D30, conversão, custo) na coluna "Ajustar". Opções: repetir piloto com tom e frequência revisados; virar ferramenta B2B do terapeuta; ou promover B a produto principal se ele estiver melhor que A.
- **Kill:** D30 < 15%, ou conversão < 2% com clínicos sem interesse, ou custo > R$12 sem caminho, ou incidente grave.

---

## 8. Riscos principais e mitigação (top 8)

| # | Risco | Impacto | Mitigação |
|---|---|---|---|
| 1 | **Termos do WhatsApp Business contra provedores de IA** (15/01/2026); Brasil protegido só por medida preventiva do Cade, mantida em 04/03/2026, com inquérito em curso [verificar] | Perda do canal inteiro | Parecer jurídico na fase 0; posicionar como assistente vertical de organização; banco e fluxos desacoplados do conector; plano B pronto (página web instalável com push, SMS/RCS); acompanhar o processo no Cade todo mês |
| 2 | **Banimento do número na fase 2** (API não oficial) | Fase 2 para | Número reserva aquecido, até 100 usuários, só opt-in, volume baixo, canal alternativo de aviso; número oficial nunca usado na API não oficial |
| 3 | **Enquadramento como SaMD** (RDC 657/2022) e claims indevidos | Registro na Anvisa, multa | Só "organização e apoio ao tratamento"; nunca dose, diagnóstico ou score com corte; relatório descritivo e autorrelatado; revisão de todo texto pelo advogado |
| 4 | **LGPD e dado de saúde** (inclui o próprio diagnóstico) | Sanção da ANPD, perda de confiança | Nenhum dado de saúde antes da API oficial e dos DPAs; consentimentos separados; RIPD; minimização; exclusão dos dados da fase 2 |
| 5 | **Crise e risco de suicídio** | Dano grave ao usuário | Protocolo fixo sem IA, revisado por psicólogo; exclusão de ideação ativa na triagem; revisão humana dos alertas; aviso de que não há monitoramento 24h |
| 6 | **Retenção e conversão baixas** (benchmark 3,3% em D30; FOCUS ADHD sem ganho de adesão; Tiimo e Meta AI como alternativas) | H1, H2 e H5 falham | Tom sem culpa, teto de mensagens, horário de silêncio, "Hoje não"; trial com resultado visível ("você lembrou de 23 compromissos"); cancelamento fácil |
| 7 | **Ética CFP/CFM no canal clínico e baixa adesão dos psicólogos** | Canal some; H3 e H4 sem teste | Zero contrapartida ao profissional; termo revisado por advogado; recrutamento desde a semana 1; plano sem braço clínico se < 8 psicólogos |
| 8 | **Foco e capacidade do fundador sozinho** (duas vitrines, jurídico, recrutamento, suporte, recesso e Carnaval no meio) | Atraso e qualidade baixa | Teto em B (5 mentores, 100 alunos); regra de corte de 20% de suporte; freelancer em tempo integral nas semanas 3 a 7; psicólogo consultor para tom e crise; folga de 1–2 semanas embutida nas fases 0 e 3 |

Riscos fora do top 8, mas monitorados: custo do WhatsApp acima do previsto (medir desde o dia 1); atraso na verificação do Google Agenda (usar modo de teste até 100 usuários [verificar]); viés do piloto (clínicos escolhem pacientes engajados; tratar H3 como sinal).

---

## 9. Próximas 10 ações desta semana (07/12 a 11/12/2026)

1. **Pedir 3 orçamentos a advogados de saúde digital/LGPD** com o escopo do parecer da fase 0 (termos da Meta e Cade, SaMD, CFP/CFM, LGPD, API não oficial na fase 2) e fechar um até sexta.
2. **Confirmar a situação do CNPJ** e, se não houver, iniciar a abertura com um contador.
3. **Criar a conta Meta Business e iniciar a verificação da empresa**, já com o número que será usado só na API oficial.
4. **Comprar dois chips para a fase 2** (principal e reserva) e começar a aquecer o reserva.
5. **Criar o projeto no Google Cloud**, configurar a tela de consentimento com escopo só de leitura de eventos, publicar a política de privacidade provisória e submeter a verificação.
6. **Publicar a landing com lista de espera** em duas vitrines (TDAH e rotina de estudo), com triagem 18+.
7. **Listar 40 psicólogos/TOs e enviar os primeiros 20 convites** de entrevista; pedir ao psicólogo consultor 5 indicações.
8. **Listar 15 mentores autônomos de concurso e abordar 10**, com convite para o concierge de 3 semanas a partir de 14/12.
9. **Agendar 5 entrevistas com adultos com TDAH** para as semanas 1 e 2, usando o roteiro da seção 6.4.
10. **Escrever e datar os critérios de decisão da seção 7** e o briefing do freelancer (stack da fase 2 e conector desacoplado), pedindo 2 orçamentos.
