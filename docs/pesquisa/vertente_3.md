## Vertente 3: Nutricionistas (adesão a plano alimentar e hábitos)

Data: 07/12/2026. Só planejamento. **[verificar]** = não confirmado em fonte primária · **[I]** = inferência.

**Base rápida**
- **Público.** O guia de fiscalização do CFN (nov/2026) fala em "mais de 240 mil profissionais" no sistema CFN/CRN, somando nutricionistas e técnicos em nutrição ([CFN, guia](https://cfn.org.br/wp-content/uploads/2026/11/GUIA-PARA-FISCALIZACAO-Clinicas-de-Emagracimento-e-Aplicativos-de-Nutricao_compressed.pdf)). Não há total separado de nutricionistas: o [quadro estatístico](https://cfn.org.br/estatistica/) vai só até o 2º tri/2024 e está em planilha **[verificar]**. **[I]** Os clínicos autônomos que pagam software são uma fração desse total.
- **Ferramentas e preços (R$/mês)** ([Hackceleration 2026](https://hackceleration.com/pt/labs/melhor/software-para-nutricionista), dados de comparador **[verificar]** nos sites):
  - **Dietbox:** plano grátis; Profissional a R$49,90 por 3 meses, depois R$91,90; Premium a R$133,90. A sincronização com WhatsApp ("WhatsSync") só existe no Premium.
  - **WebDiet:** Premium a R$49,90 por 3 meses, depois R$94,90, com pacientes ilimitados e "WhatsApp Connect"; Black a R$139,90.
  - **DietSystem:** R$79,90 a partir do 3º mês, com **check-in semanal automático por WhatsApp**.
  - **Nutrium:** R$19–49, com diário do paciente e lembrete de consulta.
  - **Nutrixy:** R$45,90.
  - **DietSmart:** R$67–87.
- **Evidência.** Em meta-análise de 14 ECRs (n=1.337), intervenção por celular (sobretudo SMS) gerou −1,44 kg a mais que o controle (IC −2,12 a −0,76) ([Liu et al., *Am J Epidemiol* 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4339384)). O efeito é real e modesto. Não encontrei dado direto de "adesão à dieta" **[verificar]**. Há uma revisão de SMS para peso na *Obesity Reviews* ([Stirling](https://dspace.stir.ac.uk/bitstream/1893/30625/1/Accepted%20paper%20by%20Obesity%20Reveiws_SMS%20systematic%20review%20manuscript.pdf)), mas não a li.
- **Sinergia com TDAH.** Há meta-análise associando TDAH e obesidade em adultos ([Cortese et al., *AJP* 2016](https://www.doi.org/10.1176/APPI.AJP.2015.15020266)) e estudos que ligam TDAH a compulsão alimentar ([PMC7693832](https://pmc.ncbi.nlm.nih.gov/articles/PMC7693832)). Não abri os valores **[verificar]**.
- **Regulação.**
  - **Telenutrição:** é regida pela [Res. CFN 760/2023](https://www.machadomeyer.com.br/pt/inteligencia-juridica/publicacoes-ij/life-sciences-e-saude/cfn-atualiza-regras-de-telenutricao), que exige TCLE antes da 1ª consulta e sigilo sobre imagens, dados e diálogos.
  - **Guia do CFN de 2026:** a consulta não pode ser totalmente assíncrona. Dieta feita só por formulário mais suporte no WhatsApp é tratada como incompatível com a profissão (Código de Ética, Res. 599/2018, art. 37). O app deve ter um nutricionista responsável, e o dado de saúde deve ficar acessível só ao nutricionista. Desenvolver app não é atividade regulada pelo CFN.
  - **IA e chatbot:** o guia não menciona nenhum dos dois **[verificar]**.

---

### 1. Auxilia o projeto TDAH?
**Parcial/Sim.** Valida o motor e o fluxo de dado sensível e tem canal razoável, mas não é o público TDAH em si.
- **Ensaio jurídico:** é dado de saúde (art. 11), com TCLE e um profissional responsável. Ensaia LGPD, consentimento e o painel do profissional com risco menor que saúde mental (sem RDC 657 e sem CFM). **[I]**
- **Canal:** a sobreposição TDAH–obesidade–compulsão sugere que parte dos pacientes de nutrição tem TDAH não tratado. O nutricionista pode indicar o TDH ou o psiquiatra. **[I]**
- **Distrai:** é um segundo funil B2B e um segundo vocabulário clínico.

### 2. Fit com o motor
**Sim.** Check-in diário, lembrete e relatório ao profissional são exatamente o que o nutricionista quer entre consultas.
- **Serve como está:** lembrete escalonado (água, refeição, suplemento), Fiz/Adiar, check-in, sequência 5 de 7 (evita o "chutei o balde"), relatório semanal ao profissional e Wrapped.
- **Muda:**
  - foto do prato (custo de mídia e talvez de visão por IA);
  - modelos de rotina alimentar;
  - tom não punitivo sobre comida e peso, por risco de transtorno alimentar.
- **Fora ou com cuidado:** a IA **não pode** sugerir cardápio nem substituição, porque isso é prescrição privativa (Lei 8.234/1991). O bot só lembra o que o nutricionista definiu. **[I]**
- **Aliado:** precisa de cuidado redobrado. Comentário de terceiro sobre comida ou peso é sensível. **[I]**

### 3. Monetiza mais rápido que o TDAH B2C?
**Parcial.** Quem paga decide sozinho e já paga software, mas o mercado já vende WhatsApp a preço de sistema completo.
- **Quem paga:** o nutricionista. O ciclo é curto, de dias a semanas. **[I]**
- **Quanto [I]:** R$10–15 por paciente ativo/mês, ou pacotes de R$59 (5 pacientes) e R$119 (12). Também dá para vender o "acompanhamento entre consultas" como add-on que o nutricionista repassa ao paciente (ex.: +R$50/mês no plano dele). O teto de referência é o software inteiro a R$90–140.
- **Concorrência:** DietSystem (check-in no WhatsApp), Dietbox Premium e WebDiet já têm algo em WhatsApp. O diferencial tem de ser a qualidade da adesão (escalonamento e sem culpa), não o canal. **[I]**
- **Alternativa:** integrar com Dietbox ou WebDiet, em vez de competir com eles **[verificar]** se há API.

### 4. Custo mais baixo?
**Não.** O custo por usuário é igual ou maior, e o jurídico é parecido com o do TDAH.
- **Mensagens:** a rotina alimentar pede de 3 a 6 toques por dia, ou seja, mais mensagens que o TDAH. Foto exige mídia e, se houver análise, LLM com visão. **[I]**
- **Jurídico:** art. 11, TCLE, sigilo e possível exigência de responsável técnico nutricionista (Res. 702/2021) **[verificar]**. É mais barato que saúde mental, mas não é barato.
- **Aquisição:** B2B2C, com 1 nutricionista trazendo N pacientes. É barato via CRN, cursos e influenciadores de nutrição. **[I]**
- **Suporte:** B2B exige suporte rápido.

### 5. Riscos
- **Regulatório e ética:** o guia do CFN combate "formulário mais WhatsApp" no lugar de consulta. Se o produto parecer substituir o acompanhamento, vira alvo de fiscalização. É preciso posicioná-lo como complemento da consulta síncrona. **[I]**
- **Transtorno alimentar:** sequências, ranking e foco no peso podem prejudicar quem tem compulsão ou anorexia. A sequência deve ser de hábito, nunca de peso ou calorias. **[I]**
- **WhatsApp e IA:** os termos de 15/01/2026 se somam à análise de foto por IA e aumentam a exposição **[verificar]**.
- **Foco e marca:** o risco de distração do fundador continua. "Dieta" associada a TDAH pode soar como moralismo. **[I]**
- **Concorrência:** os apps incumbentes podem copiar rápido e já têm a base de nutricionistas.

### 6. Oportunidades
- **Prática no fluxo LGPD:** o TCLE, o consentimento e o painel com dado sensível ficam testados antes de entrar em saúde mental. **[I]**
- **Ponte clínica:** nutricionistas que atendem TDAH e compulsão viram canal para psiquiatras e para o TDH B2C. **[I]**
- **Programas com prazo** (30 dias de hidratação, reeducação de 8 semanas) que o nutricionista vende ao paciente. **[I]**
- **Parceria ou integração** com Dietbox, WebDiet ou Nutrium como "módulo de adesão". **[I]**
- **Dados para venda:** o nutricionista recebe relatório de adesão com dado objetivo para a próxima consulta, o que ajuda a renovar o pacote. **[I]**

---

**Nota geral: 6/10.** É o melhor ensaio do fluxo de dado sensível e tem ponte real com TDAH, mas os incumbentes já oferecem WhatsApp, e o código de ética exige posicionamento cuidadoso.

**Teste mínimo (45–60 dias)**
1. **Semanas 1–2:** entrevistar 10–15 nutricionistas clínicos autônomos, de preferência com pacientes de compulsão ou TDAH. Perguntar como fazem o acompanhamento entre consultas hoje, quanto tempo gastam no WhatsApp e se pagariam R$59–119/mês. Validar com um advogado ou com o CRN o enquadramento "complemento da consulta" e a necessidade de responsável técnico.
2. **Semanas 3–8:** piloto pago com 3–5 nutricionistas e 20–40 pacientes. Usar TCLE, lembretes só com textos definidos pelo profissional, Fiz/Adiar, check-in de água e refeição, sem IA de cardápio, e relatório semanal.
3. **Critérios de sucesso:**
   - 3 ou mais nutricionistas pagam o 2º mês;
   - pelo menos 50% dos pacientes ainda respondem na semana 6 **[I]**;
   - 1 ou mais indicações de paciente com suspeita de TDAH;
   - custo real abaixo de R$6 por paciente/mês.
4. **Critério de corte:** se ninguém pagar o 2º mês ou se o CRN sinalizar conflito ético, congelar a vertente.
