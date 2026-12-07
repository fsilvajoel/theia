## Vertente 2: Fisioterapia e adesão a exercícios domiciliares

Legenda: **[verificar]** = não confirmado em fonte primária · **[I]** = inferência.

**Contexto em 4 linhas**
- **Público:** não achei número oficial e atual de fisioterapeutas no COFFITO. **[verificar]** Os sites dos conselhos não deram dado direto; pedir o total ao COFFITO ou aos CREFITOs.
- **Ferramentas e preços:** já pagam software de clínica com WhatsApp para *agenda*, mas não para *exercício*. Fisioly custa R$44,90 a R$149,90; Kynesia, R$0 a R$89,90; Vedius, R$79,90; ZenFisio, R$79 a R$439; Physitrack, R$169 por profissional (preços segundo comparativo da própria Physitrack, ou seja, fonte interessada). ([Physitrack comparativo](https://www.physitrack.com/pt/insights/melhor-software-fisioterapia-brasil-comparativo))
- **Evidência:** a adesão ao programa domiciliar fica em ~50–70% ([Physitrack, fonte de fornecedor](https://www.physitrack.com/es/insights/hep-adherence-research-evidence)) **[verificar]**. Revisão sistemática sobre lembretes em fisioterapia (17 estudos) achou efeito positivo em 6, quase todos em resposta a questionário ou comparecimento, não em execução de exercício. A conclusão é que lembretes "podem" ajudar. ([PMC5771354](https://pmc.ncbi.nlm.nih.gov/articles/PMC5771354)) Em atividade física geral, SMS tem efeito modesto (d=0,38). ([PMC6956854](https://pmc.ncbi.nlm.nih.gov/articles/PMC6956854))
- **Regulação:** a Resolução COFFITO 619/2025 tornou a telefisioterapia permanente e revogou a 516/2020. Ela admite telemonitoramento síncrono e assíncrono e exige consentimento, registro em prontuário a cada atendimento (art. 5º) e ferramentas que protejam sigilo (art. 4º). Não proíbe WhatsApp, mas também não o autoriza expressamente. ([Normas Brasil](https://www.normasbrasil.com.br/norma/resolucao-619-2025_480866.html), [resumo Physitrack](https://www.physitrack.com/pt/insights/resolucao-coffito-619-2025-telefisioterapia-brasil)) **[verificar]** texto oficial no DOU.

### 1. Auxilia o projeto TDAH?
**Parcial: valida o fluxo "profissional configura, bot acompanha, relatório" com dado de saúde, mas gera pouco caixa e quase nenhum canal para TDAH.**
- Obriga a construir o que o TDAH também vai exigir: consentimento pelo art. 11 da LGPD, painel do profissional, registro exportável para prontuário. **[I]**
- O risco é menor que em saúde mental: não há diagnóstico nem promessa terapêutica pelo bot. Mas o dado continua sensível (dor, lesão, cirurgia).
- Pouca sobreposição de público com TDAH adulto, então serve mal como canal de aquisição. **[I]**

### 2. Fit com o motor
**Sim, o núcleo (lembrete escalonado, Fiz/Adiar, sequência 5 de 7, relatório semanal) serve quase como está.**
- **Serve:** o lembrete no horário do exercício, o Fiz/Adiar, a sequência sem culpa (o paciente pula dias com dor), o relatório semanal ao fisio e o aliado (familiar de idoso ou de pós-operatório).
- **Muda:** link ou vídeo do exercício em cada lembrete (vídeo melhora a adesão, segundo Emmerson et al. citado na mesma fonte), escala de dor de 0 a 10 no check-in e **alerta ao fisio quando a dor sobe**.
- **Sobra:** brain dump, quebra de tarefa com IA e Wrapped (este com pouco apelo em reabilitação). **[I]**
- **Novo risco técnico:** o alerta de dor cria expectativa de resposta clínica. É preciso deixar claro que "o bot não atende urgência".

### 3. Monetiza mais rápido que o TDAH B2C?
**Parcial: quem paga é o fisio ou a clínica, com ciclo curto, mas o ticket tem que caber ao lado de softwares de R$45 a R$170.**
- **Quem paga:** fisio autônomo ou clínica de ortopedia/esportiva que cobra pacote de sessões. **[I]**
- **Quanto:** R$8–15 por paciente ativo/mês, ou um add-on de R$49–99 para até ~10 pacientes **[I]**. O Physitrack a R$169 mostra que há quem pague por HEP (programa de exercícios domiciliares). O pacote particular de fisio (R$100+ por sessão **[verificar]**) permite repassar o custo ao paciente.
- **Ciclo:** autônomo decide sozinho (dias); clínica com vários fisios leva semanas. **[I]**
- **Ressalva:** o diferencial "WhatsApp em vez de app" precisa provar que gera mais adesão que o PhysiApp e afins. Ainda não há dado. **[I]**

### 4. Custo mais baixo?
**Parcial: mensagens e aquisição podem sair mais baratas, mas o jurídico e o suporte não caem muito.**
- **Mensagens:** rotina de 1–2 lembretes por dia, sem IA conversacional, sai **abaixo dos R$4,60** do TDAH. **[I]**
- **Duração:** o episódio de reabilitação dura semanas, não é uso contínuo. Isso dá menos custo por paciente, mas também menos receita recorrente. **[I]**
- **Jurídico:** continua sendo dado de saúde: termo de consentimento, DPA com a clínica, papel de operador. Reaproveita o pacote do TDAH, mas não o elimina.
- **Aquisição:** é B2B, com 1 fisio trazendo N pacientes. É mais barato que o B2C de TDAH. **[I]**

### 5. Riscos
- **Regulatório:** se o bot sugerir ajuste de exercício por dor, pode virar SaMD (Anvisa RDC 657/2022) ou ato profissional. **Regra: o bot só lembra e registra; a decisão é sempre do fisio.** **[I]**
- **WhatsApp:** a 619/2025 pede ferramentas que garantam sigilo. O uso da API oficial ajuda, mas a política de 15/01/2026 sobre IA na API segue como risco transversal. **[verificar]**
- **Concorrência:** Physitrack (global, com RTM), Fisioly e Vedius já têm WhatsApp para agenda e podem estender para exercício rapidamente. **[I]**
- **Foco e marca:** é o terceiro público para um fundador solo. A marca "TDH" não conversa com reabilitação. **[I]**

### 6. Oportunidades
- **Integração em vez de concorrência:** vender como camada de adesão para quem já usa Fisioly, Kynesia ou ZenFisio. **[I]**
- **Pós-operatório e idosos**, com aliado familiar: há dor clara e disposição de pagar do familiar. **[I]**
- **Planos de saúde e clínicas de convênio**, onde a adesão reduz sessões extras. Fica para uma etapa 2, por ter ciclo longo. **[I]**
- **Aprendizado transferível:** o relatório de adesão em formato "prontuário" serve diretamente ao plano clínico do TDAH. **[I]**

### Nota geral: **5/10**
Bom ensaio do fluxo clínico com dado sensível e de baixa complexidade, mas a evidência de lembrete em fisioterapia é fraca, o mercado de software já está ocupado e a sinergia de canal com TDAH é baixa.

### Teste mínimo (45 dias)
1. Recrutar **5 fisios autônomos** (ortopedia ou esportiva, atendimento particular) que já mandam exercício por WhatsApp à mão.
2. Configurar até 10 pacientes por fisio: lembrete com link de vídeo do próprio fisio, Fiz/Adiar, dor de 0 a 10 e relatório semanal. Sem IA, com consentimento assinado e registro exportável para prontuário (art. 5º da 619/2025).
3. Cobrar **R$49/mês** desde o início (ou R$10 por paciente).
4. **Medir:** % de Fiz por lembrete enviado, retenção do paciente nas sessões contra o histórico do próprio fisio, custo real de mensagens por paciente e horas de suporte por semana.
5. **Critério de continuar:** ≥3 dos 5 fisios renovam pagando, adesão relatada ≥60% na semana 4 e suporte abaixo de 3 h/semana. Caso contrário, arquivar e reaproveitar só o fluxo de consentimento e relatório no TDAH.

### Fontes
- [Resolução COFFITO 619/2025 (Normas Brasil)](https://www.normasbrasil.com.br/norma/resolucao-619-2025_480866.html)
- [Physitrack – resumo da 619/2025](https://www.physitrack.com/pt/insights/resolucao-coffito-619-2025-telefisioterapia-brasil)
- [Physitrack – comparativo de software no Brasil](https://www.physitrack.com/pt/insights/melhor-software-fisioterapia-brasil-comparativo)
- [Physitrack – evidência de adesão a HEP](https://www.physitrack.com/es/insights/hep-adherence-research-evidence)
- [Revisão sistemática: lembretes em fisioterapia (PMC5771354)](https://pmc.ncbi.nlm.nih.gov/articles/PMC5771354)
- [Smith et al. 2019 – SMS e atividade física (PMC6956854)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6956854)
