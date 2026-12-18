# Projeto TDH: Etapa 3, plano de MVP

_**Plano original, de referência de tom e hipóteses.** Onde divergir do estado atual (crise fora desta entrega, sem remédio nem humor, MVP gratuito, retenção da bateria apagada no fim da fase), vale `docs/project/project-status.md`._

_Somente planejamento: nada será desenvolvido nesta etapa. Base: etapas 1 e 2. Legenda: [premissa] = estimativa a validar; [verificar] = confirmar em fonte oficial antes de usar._

---

## 1. Objetivo e hipóteses

**Objetivo:** com o menor custo e no menor prazo, descobrir se adultos com TDAH usam com frequência uma secretária no WhatsApp, se pagam por ela e se o vínculo com o clínico aumenta a retenção. O MVP serve para aprender. Escala vem depois.

| # | Hipótese | Como medir | Meta de sucesso [premissa] |
|---|---|---|---|
| H1 | Lembretes ativos no WhatsApp geram uso recorrente sem virar ruído | Semanas ativas com 1+ tarefa concluída (north-star); taxa de "Fiz" | ≥ 50% ativos semanais na semana 4 |
| H2 | Retenção é muito maior que a média de apps de saúde mental (~3,3% D30) | D30 e D60 | D30 ≥ 30% |
| H3 | Pacientes com clínico vinculado retêm mais (accountability) | D30 com vs. sem clínico | Diferença ≥ 10 p.p. |
| H4 | Clínicos leem e valorizam o relatório semanal | Taxa de abertura; entrevista; NPS do clínico | ≥ 60% dos relatórios abertos; ≥ 50% dizem que pagariam |
| H5 | Usuário paga ~R$24,90/mês após trial de 14 dias | Conversão do trial em pagamento (Pix) no fim do piloto | ≥ 20% dos que terminam o trial (mínimo aceitável 10%) |
| H6 | Custo por ativo cabe no preço com a cobrança da Meta de out/2026 | Custo real (WhatsApp + LLM + áudio + infra) ÷ ativos, medido na Fase 2 | ≤ R$6 (estimativa em escala ~R$4,60) |
| H7 | Tom sem culpa reduz abandono após falhas | Reativação após 3+ dias parado | ≥ 40% reativam |

**Fora do que o MVP testa:** B2B corporativo, operadoras, farma, monetização de dados.

## 2. Público do piloto

- **Pacientes:** 60–100 adultos (18+) com diagnóstico de TDAH autodeclarado ou confirmado por clínico, que usam WhatsApp todos os dias. Sem crise ativa nem internação recente.
- **Dois braços:** ~50% vindos de clínicos parceiros (com vínculo) e ~50% vindos de comunidades e conteúdo (sem vínculo), para testar H3.
- **Clínicos:** 8–15 psicólogos e psiquiatras parceiros, gratuitos, sem nenhuma contrapartida financeira (CFM/CFP).
- **Exclusões:** menores de 18 anos (ECA e consentimento dos pais ficam para depois), ideação suicida ativa declarada na triagem (encaminhar ao cuidado).
- **Recrutamento:** clínicos parceiros, grupos e perfis de TDAH no Instagram/TikTok, lista de espera em landing page.

## 3. Escopo

### 3.1 No MVP (vem do mapa de recursos, fase MVP)
1. Onboarding conversacional com consentimento LGPD granular
2. Captura de tarefas por texto e por **áudio (brain dump)**, que vira lista confirmada com botões
3. **Lembretes escalonados** (até 3 toques) com botões Fiz / Adiar / Hoje não
4. **Quebra de tarefa com IA** ("quebra isso")
5. **Check-in de medicação** (Sim / Não / Esqueci; só registro, sem nenhuma orientação de dose)
6. **Check-in de humor** (1–5)
7. **Sequência sem culpa** ("5 de 7 dias", folgas)
8. Resumo semanal ao usuário e **relatório semanal ao clínico** (link/PDF, só com consentimento)
9. Comandos de controle: PAUSAR, PARAR, MEUS DADOS, APAGAR, AJUDA
10. **Protocolo fixo de crise** (sem IA conduzindo): resposta padronizada com CVV 188 e SAMU 192

### 3.2 Fora do escopo (V2+)
Pré-consulta, rotinas cronometradas, body doubling, estimativa de tempo, aliado familiar, metas semanais, Wrapped, painel web do clínico (no MVP basta link/PDF), microlições de TCC, pontos e recompensas, scan de lista, pagamento integrado no app (no piloto o Pix é manual), app próprio, menores de idade, nudging adaptativo com bandit.

**Nunca, nem depois:** ajuste de dose, sugestão de diagnóstico, escalas com ponto de corte, IA conduzindo crise, gamificação punitiva.

### 3.3 Fluxos conversacionais principais (exemplos)

**Onboarding**
> Bot: Oi! Sou a Tê, sua secretária pra rotina. Não sou médica nem terapeuta, só te ajudo a lembrar e organizar. Posso te explicar como cuido dos seus dados? [Pode] [Depois]
> Bot: Guardo suas tarefas e check-ins pra te lembrar. Não guardo seus áudios. Você pode apagar tudo quando quiser mandando APAGAR. Topa? [Aceito] [Ler termos]
> Bot: Quer registrar o remédio também? É opcional. [Sim] [Agora não]

**Brain dump por voz**
> Usuário: 🎤 (áudio de 40 s)
> Bot: Entendi 4 coisas: 1) pagar luz até sexta, 2) responder a Ana, 3) marcar dentista, 4) comprar ração. Tá certo? [Confirmar] [Corrigir]
> Bot: Quando te lembro de pagar a luz? [Hoje 19h] [Amanhã cedo] [Outro horário]

**Lembrete escalonado**
> Bot (19h): Hora de pagar a luz ⚡ [Fiz] [Adiar 30 min] [Hoje não]
> Bot (19h30, sem resposta): Lembrete rapidinho: luz. Leva 2 min no app do banco. [Fiz] [Adiar]
> Bot (20h30, último toque): Última chamada de hoje. Se não der, tudo bem, amanhã eu lembro de novo. [Fiz] [Amanhã]

**Quebra de tarefa**
> Usuário: quebra isso: arrumar o quarto
> Bot: Bora em passos pequenos: 1) roupas no cesto (5 min) 2) lixo num saco (3 min) 3) cama (2 min). Começo o 1º agora? [Bora] [Mais tarde]

**Check-ins**
> Bot (9h): Tomou o remédio hoje? [Sim] [Não] [Esqueci]
> Bot (21h): Como foi seu dia? [1 😣] [2] [3] [4] [5 😄]

**Reentrada sem culpa**
> Bot: Sumiu uns dias, tudo bem, a vida acontece. Sua sequência tá guardada: 4 de 7 nesta semana. Quer escolher uma coisa só pra hoje?

**Crise (protocolo fixo, gatilho por palavras-chave e revisão humana)**
> Usuário: não aguento mais, queria sumir
> Bot: Sinto muito que você esteja passando por isso. Não sou capaz de te ajudar como uma pessoa pode. Ligue agora para o CVV no 188 (24h, gratuito) ou acesse cvv.org.br. Em emergência, ligue para o SAMU no 192. Se tiver um profissional que te acompanha, procure essa pessoa. Pausei seus lembretes. Quando quiser voltar, mande VOLTAR.

## 4. Jornadas

### 4.1 Paciente
1. **Descoberta:** clínico entrega um cartão/QR com código de vínculo ou o paciente chega pela landing/comunidade.
2. **Onboarding (≤ 5 min):** clique no link wa.me → apresentação → aviso "não é tratamento" → consentimentos separados: (a) uso do serviço, (b) dados de saúde (remédio/humor) opcional, (c) compartilhar relatório com o clínico opcional e revogável, (d) pesquisa do piloto (entrevistas). Escolhe horários de check-in e de silêncio.
3. **Dia típico:** 9h check-in de remédio → tarefas e lembretes ao longo do dia (máx. ~4–6 mensagens proativas por dia [premissa]) → captura avulsa por áudio → 21h check-in de humor e fechamento ("hoje você concluiu 3, bom!").
4. **Semanal (domingo):** resumo ao usuário (tarefas concluídas, sequência, humor médio) e aviso: "Seu relatório vai pra Dra. X amanhã. [Ver antes] [Não enviar desta vez]".
5. **Saída:** PAUSAR, PARAR ou APAGAR a qualquer momento, por uma mensagem.

### 4.2 Clínico
1. **Recrutamento:** conversa 1:1 e termo de parceria de piloto (sem remuneração, sem comissão).
2. **Onboarding:** cadastro simples (nome, CRM/CRP, e-mail/WhatsApp), recebe códigos de vínculo e um guia de 1 página de como apresentar o serviço ao paciente sem prescrevê-lo.
3. **Vínculo:** paciente digita o código, consente e o clínico é avisado de que o vínculo foi ativado.
4. **Relatório semanal (segunda):** link seguro com expiração (ou PDF protegido) contendo: % de dias com check-in, adesão autorrelatada de medicação, humor (série semanal, sem interpretação), tarefas concluídas vs. criadas, padrão de horários. Rodapé: "Dados autorrelatados. Não substitui avaliação clínica."
5. **Feedback:** formulário de 2 perguntas no próprio relatório + entrevista na semana 4 e no fim.

## 5. Arquitetura em alto nível

```
Usuário (WhatsApp)
   │
WhatsApp Cloud API (direto na Meta ou via BSP)
   │  webhook
Orquestrador (backend ou ferramenta no-code)
   ├─ Agendador de lembretes/check-ins (fila + cron)
   ├─ Transcrição de áudio (descarta o áudio após transcrever)
   ├─ LLM (extrair tarefas, quebrar tarefas, só com prompts fechados)
   ├─ Detector de crise (palavras-chave + regra) → resposta fixa + alerta à equipe
   ├─ Banco de dados (região BR ou com cláusulas de transferência; criptografia)
   └─ Gerador de relatório (link com expiração / PDF)
Painel interno simples (equipe): métricas, alertas de crise, opt-outs
```

Princípios: minimizar dados (não guardar áudio nem conversa bruta além do necessário), LLM sem treino com os dados (contrato), logs com pseudônimo, controle de templates para não estourar o custo.

### 5.1 Acesso ao WhatsApp (BSP)

| Opção | Prós | Contras |
|---|---|---|
| **Cloud API direta (Meta)** | Sem mark-up, documentação oficial, controle total | Exige backend próprio, verificação da empresa, mais esforço técnico |
| **Twilio** | Muito estável, bons SDKs, sandbox rápido | Taxa por mensagem somada à da Meta, cobrança em US$ |
| **360dialog** | Barato (mensalidade fixa, sem mark-up por mensagem) [verificar] | Pouco além da API, suporte básico |
| **BSPs brasileiros (Blip, Zenvia, Take, Gupshup BR)** | Suporte em pt-BR, nota em R$, alguns têm construtor de fluxo | Mensalidades mais altas, contrato com fidelidade, menos flexíveis |
| **APIs não oficiais (Evolution API, Baileys, WPPConnect, Z-API)** | Quase sem custo (R$0 + VPS ~R$50; Z-API a partir de R$97/número) e rápido | Violam os termos da Meta, risco de banimento e de LGPD. **Decisão do Joel: usar só na Fase 1 de validação**, com as salvaguardas da seção 12 |

### 5.2 Caminhos de stack

| Caminho | Composição sugerida | Prós | Contras | Custo/prazo [premissa] |
|---|---|---|---|---|
| **A. Concierge / "Mágico de Oz"** (pré-MVP) | 1 número WhatsApp Business (app comum) operado por pessoas + planilha + lembretes manuais/agendados | Valida H1, H3, H4, H5 em 2–3 semanas quase sem custo; aprende o tom | Não escala (~20–30 usuários); trabalho manual pesado; precisa de cuidado redobrado com LGPD | R$0–2 mil; 2 semanas |
| **B. No-code / low-code** | Cloud API ou 360dialog + Make + Supabase/Airtable + API de LLM + Whisper; relatório via Google Docs/PDF gerado | Barato, rápido, 100–300 usuários; troca fácil de fluxos | Lógica de agendamento fica frágil; dívida técnica; Airtable/Make guardam dado sensível fora do BR (avaliar) | R$10–30 mil; 4–6 semanas |
| **C. Código enxuto** | Node/Python (FastAPI) + Postgres + fila (Redis/cron) + Cloud API + LLM, em nuvem com região SP | Controle, segurança, custo menor por usuário, base para V2 | Mais caro e lento no início; exige dev sênior | R$40–80 mil; 8–10 semanas |
| **D. Plataforma de chatbot (Blip, Botpress, Typebot)** | Construtor visual + BSP do mesmo fornecedor | Fluxos visuais rápidos, suporte | Lembretes proativos e lógica de sequência ficam difíceis; lock-in; mensalidade | R$15–35 mil; 4–6 semanas |

**Recomendação (revisada):** A (2 semanas, 20–30 pessoas) → Fase 1: B com API não oficial (Evolution API + base em Python, ver etapa8), até 100 usuários e sem dados de saúde reais → Fase 2: migrar para API oficial (Meta Cloud API direto, ou 360dialog acima de ~500 usuários) antes do piloto com dados de saúde e clínicos → C só se as métricas passarem os critérios de sucesso. Detalhes na seção 12.

## 6. Métricas e critérios

**North-star:** semanas ativas com 1+ tarefa concluída por usuário.

| Grupo | Métricas |
|---|---|
| Ativação | % que conclui onboarding; % que cria 3+ tarefas na 1ª semana |
| Engajamento | Ativos diários/semanais; respostas a lembretes em 2h; taxa de Fiz/Adiar/Hoje não; mensagens proativas por usuário |
| Retenção | D7, D30, D60; reativação após 3+ dias; opt-out (PARAR) por semana |
| Clínico | % de relatórios abertos; nota de utilidade (1–5); intenção de pagar R$99 |
| Monetização | Intenção de pagar (Van Westendorp curto); conversão em pré-venda Pix |
| Custo | Custo/ativo/mês por componente (Meta, BSP, LLM, transcrição) |
| Segurança | Eventos de crise detectados; tempo até revisão humana; falsos negativos achados em auditoria |

**Critérios de decisão ao fim do piloto (8 semanas) [premissa]:**
- **Seguir (construir C e lançar beta pago):** D30 ≥ 30%, ≥ 50% semanais ativos na semana 4, conversão ou pré-venda ≥ 5%, custo ≤ R$7/ativo, ≥ 60% dos relatórios abertos.
- **Ajustar e repetir piloto:** D30 entre 15% e 30% ou conversão entre 2% e 5%. Revisar tom, frequência e proposta.
- **Pivotar/parar:** D30 < 15%, ou conversão < 2% com clínicos sem interesse, ou custo > R$12/ativo sem caminho de redução. Considerar pivô para B2B clínico (ferramenta do terapeuta) em vez de B2C.
- **Parada imediata:** qualquer incidente grave de segurança do paciente mal conduzido ou vazamento de dados.

## 7. Cronograma e equipe

| Semana | Atividade |
|---|---|
| 0 (pré) | Parecer jurídico, RIPD inicial, termos; recrutar clínicos; landing com lista de espera |
| 1–2 | Concierge (caminho A) com 20–30 usuários; roteiros e tom; entrevistas |
| 3–6 | Construção no-code (caminho B); verificação da empresa na Meta; aprovação de templates; testes internos e de crise |
| 7 | Beta fechado com 10–15 usuários; correções |
| 8–15 | Piloto de 8 semanas com 60–100 pacientes e 8–15 clínicos |
| 12 | Revisão de meio de piloto (D30, custo, crise) |
| 16 | Teste de pré-venda; entrevistas finais; relatório de decisão |

Total: ~16 semanas (4 meses) até a decisão.

**Equipe mínima:**
- Fundador(a)/PM: produto, recrutamento, entrevistas, operação do concierge
- 1 dev no-code/low-code (meio período, ou freelancer) — na semana 3–7 em tempo integral
- Psicólogo(a) consultor(a) (≈ 8 h/mês): tom, protocolo de crise, relatório ao clínico
- Advogado(a) de saúde digital/LGPD (pontual) + DPO terceirizado
- Opcional: designer de conversa/UX writer (pontual)

## 8. Orçamento estimado (4 meses) [premissa]

| Item | Estimativa |
|---|---|
| Dev no-code/low-code (freelancer) | R$15–30 mil |
| Psicólogo consultor (4 meses) | R$3–6 mil |
| Jurídico (parecer SaMD/CFM/LGPD, termos, RIPD) | R$8–20 mil |
| DPO terceirizado | R$2–4 mil |
| WhatsApp: Fase 1 não oficial (VPS, chips, LLM) + Fase 2 oficial para ~100 ativos × 2 meses (tarifa Meta ~R$350/mês) | R$1–2 mil |
| BSP / ferramentas (banco, domínio) | R$1–3 mil |
| LLM + transcrição | R$0,3–1 mil |
| Recrutamento (anúncios, landing, brindes simbólicos a participantes, sem dinheiro a clínicos) | R$2–5 mil |
| Reserva/contingência (15%) | R$5–10 mil |
| **Total** | **~R$37–80 mil** |

Sem contar remuneração do fundador. O caminho A sozinho custa menos de R$5 mil + jurídico. Custos detalhados por fase, provedor e cenário (50 a 2.000 usuários) em custos_MVP_WhatsApp.xlsx.

## 9. Riscos e mitigação

| Risco | Impacto | Mitigação |
|---|---|---|
| **Custo do WhatsApp** (desde out/2026 a Meta cobra também respostas na janela de 24h; Luzia saiu por custo) | Margem e caixa | Trial de 14 dias em vez de freemium permanente; menos mensagens e mais botões por mensagem; agrupar lembretes em resumo; medir custo por ativo desde o dia 1; confirmar rate card oficial da Meta para o Brasil [verificar]; plano B: Telegram/web para usuários pesados |
| **Enquadramento como SaMD (Anvisa RDC 657/2022)** | Exigência de registro, multa | Posicionar como organização e bem-estar; nunca dose, diagnóstico, score com corte ou alerta clínico; relatório só descritivo e autorrelatado; parecer regulatório escrito antes do piloto; revisar todo texto de marketing |
| **LGPD (dado de saúde, art. 11)** | Sanção da ANPD, perda de confiança | Consentimento específico e destacado, granular e revogável; RIPD; minimização (sem áudio guardado); criptografia; DPO; contratos com operadores (Meta, BSP, LLM, nuvem) com cláusulas de não-treino e transferência internacional; exportação e exclusão por comando |
| **Crise / risco de suicídio** | Dano grave ao usuário, reputação | Protocolo fixo (não-IA) com CVV 188 e SAMU 192; detecção por palavras-chave conservadora; alerta para revisão humana em até X horas no horário comercial [premissa]; aviso claro de que não há monitoramento 24h; exclusão de ideação ativa na triagem; revisão do protocolo por psicólogo; registro de incidentes |
| **Ética CFM/CFP no canal clínico** | Processo ético do clínico, perda do canal | Zero comissão ou benefício ao clínico; benefício vai ao paciente; termo de parceria revisado por advogado |
| **Lembretes viram ruído / churn** | H1 falha | Limite diário; horário de silêncio; "Hoje não" sem culpa; ajuste semanal de frequência perguntado ao usuário |
| **Erro do LLM** (tarefa errada, tom inadequado, conselho médico) | Confiança, risco SaMD | Sempre confirmar com botões; prompts restritos; recusa a temas médicos com resposta padrão; amostra semanal revisada por humano |
| **Banimento do número** | Serviço para | Fase 1 (não oficial, risco aceito): número reserva aquecido, até 250 usuários por número, canal alternativo de aviso, volume baixo, só opt-in. Fase 2: só API oficial, templates aprovados, baixa taxa de bloqueio |
| **Termos do WhatsApp Business contra provedores de IA** (vigentes desde 15/01/2026; Brasil protegido só por medida preventiva do Cade, inquérito em curso [verificar]) | Perda do canal inteiro | Parecer jurídico sobre se um assistente vertical se enquadra; plano B pronto (página web instalável com push, SMS/RCS); dados e fluxos desacoplados do canal. Luzia e Zapia já migraram para app próprio |
| **Viés do piloto** (clínicos escolhem pacientes engajados) | Conclusão errada em H3 | Registrar origem; comparar perfis; tratar H3 como sinal, não prova |

## 10. Checklist jurídico pré-lançamento

- [ ] Empresa constituída (CNPJ) e conta Meta Business verificada
- [ ] Parecer regulatório: não enquadramento como SaMD (RDC 657/2022) e revisão de claims
- [ ] Parecer ético: modelo de parceria com clínicos conforme Código de Ética Médica (CFM) e do Psicólogo (CFP); termo de parceria sem remuneração
- [ ] Termos de Uso com aviso "não é serviço de saúde nem de emergência"
- [ ] Política de Privacidade em linguagem simples
- [ ] Termos de consentimento separados: uso, dados de saúde, compartilhamento com clínico, participação em pesquisa do piloto
- [ ] RIPD (Relatório de Impacto à Proteção de Dados) concluído
- [ ] Encarregado (DPO) nomeado e canal publicado
- [ ] Mapeamento de dados e operadores; contratos (DPA) com Meta/BSP, provedor de LLM, transcrição, nuvem e no-code, incluindo transferência internacional e proibição de treino
- [ ] Política de retenção e exclusão (ex.: áudio descartado na hora, dados apagados X dias após saída)
- [ ] Plano de resposta a incidentes de segurança (comunicação à ANPD e titulares)
- [ ] Protocolo de crise escrito, revisado por psicólogo e por advogado
- [ ] Verificação de idade (18+) no onboarding
- [ ] Avaliar se o piloto com coleta para publicação exige CEP/CONEP; se só melhoria de produto, documentar
- [ ] Registro de marca (INPI) do nome escolhido
- [ ] Regras do CDC para pré-venda e cancelamento por uma mensagem
- [ ] Política de Comércio e de Mensagens do WhatsApp Business revisada (categorias de templates, opt-in)

## 11. Próximos passos antes de desenvolver

1. **Entrevistas de descoberta:** 15–20 adultos com TDAH e 8–10 clínicos (dor, rotina, disposição a pagar, leitura do relatório).
2. **Validar o custo do WhatsApp:** feito em custos_MVP_WhatsApp.xlsx. Falta confirmar o rate card oficial da Meta em R$ e medir o volume real de mensagens por usuário na Fase 1.
3. **Contratar parecer jurídico** (SaMD, CFM/CFP, LGPD) e começar a RIPD.
4. **Escrever os roteiros conversacionais** completos e o protocolo de crise; revisar com psicólogo.
5. **Definir nome, persona e tom** (sem culpa, curto, com botões) e testar 2–3 variações com usuários.
6. **Recrutar 8–15 clínicos parceiros** e montar a lista de espera de pacientes (landing + comunidades).
7. **Rodar o concierge (caminho A)** por 2 semanas antes de qualquer automação.
8. **Fechar os critérios de decisão** (seção 6) por escrito antes do piloto, para evitar viés na leitura dos resultados.
9. **Escolher o provedor oficial da Fase 2** (Meta direto ou 360dialog) com base no volume medido na Fase 1. Twilio e Blip Go ficaram mais caros na planilha.

## 12. Fases de acesso ao WhatsApp e modelo de entrada (revisado)

### Fase 1: validação com API não oficial
- **Stack:** Evolution API auto-hospedada (sobre Baileys) + FastAPI + Postgres (Supabase) + Procrastinate + LLM barato + transcrição, no homeserver com Coolify (ver etapa8 e deploy). Z-API como alternativa gerenciada.
- **Custo:** ~R$110–130/mês em dinheiro para 50–100 usuários, mais ~R$3,6 mil de setup (60 h valoradas).
- **Riscos aceitos pelo Joel:** banimento do número, violação dos termos do WhatsApp, LGPD.
- **Salvaguardas:** até 100 usuários com opt-in; sem dados de saúde reais (check-in de medicação e humor desligados ou fictícios); aviso de que é protótipo e não é serviço de saúde nem de emergência; número reserva aquecido e canal alternativo de aviso; banco e fluxos desacoplados do conector; apagar os dados ao fim da fase.
- **Gatilho para migrar:** passar de 100 usuários, primeiro banimento, ou sinal positivo em H1 e H5, o que vier primeiro.

### Fase 2: API oficial
- **Provedor:** Meta Cloud API direto (mais barato em todos os cenários). 360dialog empata acima de ~500 usuários e simplifica a operação. Twilio custa ~2x por cobrar também as mensagens recebidas. Blip Go é inviável para lembretes proativos (cobra por disparo).
- **Custo por usuário ativo em dinheiro (Meta direto):** ~R$5,70 com 50 usuários, ~R$4,60 com 2.000. Só a tarifa da Meta dá ~R$3,80.
- **Piloto com clínicos e dados de saúde só nesta fase**, com os contratos (DPA) da seção 10.

### Modelo de entrada: trial de 14 dias
- O freemium permanente com teto de 30 mensagens não fecha a conta (contribuição negativa por pagante, pois cada pagante carrega ~19 grátis). O trial de 14 dias empata com ~90 pagantes sem salários ou ~1.460 com equipe enxuta (≈1.150 contando 60 clínicos pagantes).
- No piloto: todos começam com trial completo; no fim de 14 dias, oferta de assinatura por Pix (mede H5). Quem não converte recebe uma despedida sem culpa e a opção de voltar.

### Canal corporativo e Wellhub
- Contrato direto por elegível (R$3–8 por colaborador/mês) é viável: com ativação de 5–20%, a margem fica em ~R$3,60–4,30 por elegível a R$5.
- No Wellhub, o repasse por usuário ativo precisa passar de ~R$5,14/mês para cobrir o custo variável. Não entra no MVP; abordar depois do piloto, com dados de D30.

## 13. Ajustes do MVP após a conversa de decisão

### 13.1 Plataforma x WhatsApp
**Decisão: MVP só no WhatsApp, com uma "plataforma" mínima.** O maior trunfo para quem tem TDAH é não precisar abrir nada; uma plataforma pede justamente o que esse público falha em fazer (lembrar de entrar). Construir os dois dobra escopo, custo e tempo antes de provar a retenção pelo WhatsApp.
- No MVP, a parte web é só: painel/resumo do clínico e uma página do paciente com Wrapped e histórico, enviada por link pelo bot. Mede-se quem clica.
- **Gatilho para V2:** se mais de 30% dos usuários abrirem o link toda semana, a plataforma gamificada vira V2, focada em trilhas de microlições de TCC (lacuna real: o Inflow faz isso, mas em inglês, caro e com muito texto).
- A gamificação estilo Duolingo não se copia direto: em rotina com TDAH, streak e XP viram culpa rápido (caso Habitica). O app de inglês citado pelo Joel é só referência de mecânica (Joel é aluno, não dono do motor).

### 13.2 API não oficial só para validação inicial
Para dados de saúde, não é recomendada: Baileys, Evolution, WPPConnect e afins violam os termos do WhatsApp, o banimento é comum justamente com envio automático de lembretes, e é difícil defender LGPD para dado sensível numa conexão não autorizada. Uso aceitável: só nas primeiras semanas, com poucos conhecidos, sem dados de saúde reais e avisando que é protótipo (salvaguardas na seção 12). Piloto com pacientes e clínicos: só API oficial.

### 13.3 Alternativas para reduzir custo
1. **Um check-in por dia em vez de vários lembretes:** mensagem de manhã com o plano do dia e botões; o usuário puxa o resto. Corta 50% a 70% das mensagens pagas.
2. **Notificação push grátis como canal secundário:** página web instalável (PWA) para lembretes sem custo por mensagem; o WhatsApp fica para cobrança e check-in. Também é o plano B se a Meta restringir assistentes com IA.
3. **IA só onde gera valor:** respostas prontas e botões no dia a dia; LLM só para brain dump e quebra de tarefa, com modelo barato e cache.
4. **Teto inteligente:** sem resposta em 2 lembretes seguidos, o bot reduz o ritmo em vez de insistir.

### 13.4 Para ficar mais forte e atrativo
1. **Nicho de dor aguda:** adultos recém-diagnosticados nos primeiros 90 dias de tratamento, ou universitários com TDAH em época de provas.
2. **Aliado familiar já no MVP:** recebe só o positivo; barato, aumenta retenção e cada aliado é um usuário em potencial.
3. **Resumo pré-consulta** em vez de painel completo: uma página simples que o paciente mostra na consulta.
4. **Psicólogo como canal principal, não o psiquiatra:** vê o paciente toda semana e tem mais interesse no acompanhamento entre sessões.
5. **Trial com resultado visível:** no fim dos 14 dias, "você lembrou de 23 compromissos". Converter pela prova.
- **Descartar no MVP:** gamificação elaborada e body doubling ao vivo.

### 13.5 Integração com Google Agenda: MANTIDA no MVP (decisão do Joel)
Avisar a hora de sair para um compromisso é dor central do TDAH. Atenção: o escopo de agenda é sensível e exige verificação do Google para usuários externos, o que pode levar semanas. No piloto: pedir só leitura de eventos e iniciar a verificação logo no começo (até 100 usuários de teste podem usar app não verificado [verificar]).

### 13.6 Preço no piloto
Venda direta a R$29,90 tende a converter mal; com indicação do clínico, R$19,90 a R$29,90 é plausível ("parte do tratamento", ao lado de Venvanse R$200–400 e terapia R$400–1.000/mês). No piloto: **teste A/B R$19,90 x R$29,90** em grupos diferentes, plano anual parcelado (ex.: 12x R$16,90) e Pix. Avisar antes do fim do trial e permitir cancelar pelo próprio WhatsApp (cobrança pós-trial é a queixa nº 1 contra a Tiimo).

### 13.7 Desfechos clínicos do piloto (para virar "benefício comprovado")
Medir antes e depois: adesão (check-ins de medicação, compromissos cumpridos), sintomas (ASRS), prejuízo funcional (WFIRS) e qualidade de vida (AAQoL), com licenças e validação brasileira a verificar. Depois, estudo com universidade aprovado por comitê de ética.
