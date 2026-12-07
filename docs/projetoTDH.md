# Projeto TDH: relatório de pesquisa (etapa 1)

_Compilado em 07/12/2026. Legenda: [verificar] = não confirmado em fonte; [I] = inferência. Confira números antes de usar em pitch._

## 0. Ideia
Secretária digital no WhatsApp para pessoas com TDAH: lembretes, cobrança, organização da rotina e metas, gamificação leve, relatório para médico/psicólogo, freemium, indicação médica como canal.

## 1. Mercado e regulação (resumo)
- ~4 a 5 milhões de adultos com TDAH no Brasil [I, base 2,5–3% de prevalência], maioria sem diagnóstico. Metilfenidato fora do SUS (Conitec 2022): tratamento é pago do bolso. Diagnósticos em adultos em alta desde 2020.
- Apps de saúde mental retêm ~3,3% em 30 dias (Baumel et al., JMIR 2019). Engajamento é o risco central.
- LGPD art. 11 §4º: veda compartilhar dado de saúde para vantagem econômica (com exceções). Art. 12: dado anonimizado sai da LGPD se não for reidentificável.
- CFM: médico pode recomendar, nunca receber comissão por indicação.
- ANVISA RDC 657/2022: prometer tratar/monitorar TDAH pode enquadrar como SaMD. Posicionar como organização e bem-estar.
- WhatsApp API: desde 01/10/2026 a Meta cobra também as respostas dentro da janela de 24h (1.000 grátis por número/mês) e os templates de utilidade em qualquer momento. Brasil em R$: utilidade e serviço R$0,035, marketing R$0,32 por mensagem [verificar no rate card oficial]. A Luzia saiu do WhatsApp em 2024 por custo.

## 2. Concorrentes

### Funcionalidades
| App | Núcleo | IA | Canal | Clínico | Nota / queixas |
|---|---|---|---|---|---|
| Tiimo | Agenda visual, timer, família, cursos | Co-Planner IA | iOS, Android, web | Não | 4,8 BR; preço, grátis limitado |
| Inflow | TCC para TDAH, salas de foco, coaching | Pouca | iOS, Android (inglês) | Conteúdo clínico; comprado pela Cerebral | Trustpilot 2,6; cobrança após cancelar |
| Focus Bear | Bloqueio de apps, rotinas, lembretes escalonados | Bloqueio IA | Mobile, desktop | Não | 4,4 Play |
| Goblin Tools | Quebra de tarefas, estimador, formalizador | Núcleo | Web, mobile | Não | Sem memória nem lembretes |
| Routinery | Rotinas cronometradas, voz | Não | Mobile | Não | Recursos migram ao pago |
| Structured | Timeline, Pomodoro | Scan de listas | Mobile | Não | Sync falha |
| Habitica | Tarefas como RPG | Não | Web, mobile | Não | Pune falhas, gera vergonha |
| Finch | Pet de autocuidado, humor | Não | Mobile | Não | 4,9; pouco apoio executivo |
| Llama Life | Timer por tarefa | Não | Web, iOS | Não | Sem plano grátis |
| Brili | Rotinas visuais infantis | Não | Mobile | Não | 4,6 |
| Sunsama / Motion | Planejamento / agenda automática IA | Motion sim | Web, apps | Não | Caros, corporativos |
| Numo TDAH | Brain dump por voz, karma, comunidade | Quebra IA (Pro) | iOS | Não | 4,0 (29 aval. BR); não é brasileiro (Mindist, EUA/Ucrânia), app só em inglês |
| Spilo (Luzia) | Organizador IA genérico | Sim | WhatsApp | Não | Detalhes [verificar] |

### Monetização
| App | Modelo | Preço pago |
|---|---|---|
| Tiimo | Freemium | US$7,99/mês, US$79,99/ano; Família US$119,99/ano |
| Inflow | Assinatura + coaching | US$22,49/mês ou 95,99/ano; com coaching US$47,99/mês |
| Focus Bear | Freemium | US$9,99/mês |
| Goblin Tools | Web grátis, app pago único | ~US$2–4 |
| Routinery | Freemium | US$3,99/mês, 27,49/ano |
| Structured | Freemium + vitalício | US$2,99/mês, 9,99/ano, 29,99 vitalício |
| Finch | Freemium | ~US$70/ano |
| Llama Life | Assinatura | US$6/mês, 39/ano |
| Brili | Assinatura | US$7,99/mês, 49,99/ano |
| Numo TDAH | Freemium | R$28,90 a R$299,90 |

### Fidelização
| App | Mecânica principal |
|---|---|
| Tiimo | Tom sem culpa, comunidade, cursos |
| Inflow | Desafios, salas de foco, coaching |
| Focus Bear | Streaks, parceiro de responsabilização, lembrete escalonado |
| Habitica | XP, níveis, guildas (punitivo) |
| Finch | Pet que evolui, moeda |
| Numo | Karma, níveis, skins, times |

### Lacunas
1. Ninguém faz TDAH no WhatsApp. 2. Nenhum integra o clínico. 3. Pouco em pt-BR e em R$/Pix. 4. Sem instalar app nem criar conta. 5. Acompanhamento ativo em vez de lista passiva. 6. Body doubling barato. 7. Gamificação sem punição. 8. Plano para profissionais é inédito.

Queixas comuns: cobrança e cancelamento, grátis limitado, preço em dólar, bugs, excesso de texto, vergonha por falhas.

## 3. Mapa de recursos
| Recurso | Inspirado em | No WhatsApp | Esforço | Fase |
|---|---|---|---|---|
| Brain dump por voz | Numo | Áudio vira lista confirmada com botões | M | MVP |
| Lembretes escalonados | Focus Bear | Até 3 toques, botões Fiz/Adiar | B | MVP |
| Quebra de tarefa com IA | Goblin Tools | "Quebra isso" vira passos | M | MVP |
| Check-in de medicação | Inflow | Sim/Não/Esqueci (só registro) | B | MVP |
| Check-in de humor | Finch | Escala 1–5 com emoji | B | MVP |
| Relatório semanal ao clínico | Lacuna | PDF/link com consentimento | M | MVP |
| Sequência sem culpa | Tiimo | "5 de 7 dias", folgas | B | MVP |
| Resumo pré-consulta | Lacuna | 3 perguntas 24h antes | B | V2 |
| Rotinas cronometradas | Routinery | Uma mensagem por etapa | M | V2 |
| Body doubling pelo bot | Inflow | Foco 25 min com check-ins | B | V2 |
| Estimativa de tempo | Goblin / Llama | Estimado vs. real | B | V2 |
| Aliado familiar | Tiimo, Brili | Resumos positivos consentidos | M | V2 |
| Agenda Google | Motion | Avisos de saída (só leitura) | M | MVP (decisão do Joel, 07/12) |
| Metas semanais | Inflow | Domingo escolhe, sexta revisa | B | V2 |
| "Wrapped" mensal | Spotify | Card compartilhável | B | V2 |
| Painel web do clínico | Lacuna | Fora do WhatsApp | A | V3 |
| Microlições de TCC | Inflow | Pílula de 2 min | M | V3 |
| Pontos e recompensas | Numo, Finch | Sem punição | B | V3 |
| Formalizador de mensagens | Goblin | Reescreve e-mails | B | V3 |
| Scan de lista em papel | Structured | Foto vira tarefas | B | V3 |

Evitar: ajuste de dose, alertas diagnósticos, escalas com corte (risco SaMD); crise conduzida por IA (usar protocolo fixo com CVV 188); bloqueio de apps; coaching humano no início; gamificação punitiva; excesso de mensagens.

## 4. Fidelização inteligente (5 caminhos)
1. **Nudging adaptativo com novidade controlada**: variar formato, horário e tom; bandit aprende o que cada um responde. Métrica: resposta ao nudge em 2h. Esforço M-A.
2. **Loop clínico de responsabilização**: paciente sabe que o resumo vai ao médico (Mohr 2011, supportive accountability). Maior diferencial. Métrica: D30/D90 com vs. sem clínico. Esforço M.
3. **Body doubling**: bot "senta junto" 25 min; depois, pareamento entre usuários. Esforço B a A.
4. **Sequência autocompassiva**: contagem semanal, folgas, reentrada sem culpa (Duolingo freeze, Finch). Métrica: reativação após 3+ dias. Esforço B.
5. **Aliado e narrativa de progresso**: familiar recebe só o positivo; resumo mensal. Canal viral. Esforço B-M.

Prioridade: MVP com 4 e 2; depois 1, 3 e 5. North-star: semanas ativas com 1+ tarefa concluída.

## 5. Monetização da aplicação
Custo base (planilha custos_MVP_WhatsApp.xlsx, atualizado 07/12/2026): ~R$4,60 por usuário ativo/mês em escala com a API oficial direta (WhatsApp ~R$3,80 + LLM, áudio e infra ~R$0,80). A janela de 24h não é mais grátis desde out/2026.

| Caminho | Quem paga | Preço [I] | Observações |
|---|---|---|---|
| 1. B2C com trial de 14 dias | Paciente/família | R$24,90–29,90/mês; R$199–239/ano | Freemium permanente não fecha a conta (ver ponto de equilíbrio); trial sim |
| 2. SaaS para clínicos | Psicólogo/psiquiatra/clínica | R$79–149/mês por profissional | Médico é cliente, não recebe comissão; churn baixo |
| 3. Corporativo / Wellhub | Empresa | R$3–8 por colaborador/mês | Só dados agregados; NR-1 aumenta demanda. Viável se cobrado por elegível; no Wellhub depende do repasse por ativo (mínimo ~R$5,14) |
| 4. Operadoras | Plano de saúde | R$10–20 por beneficiário ativo | Exige evidência de desfecho; ciclo longo |
| 5. PSP farma | Indústria | Setup R$100–300 mil + R$8–15/paciente | Maior risco ético e regulatório |
| 6. Escolas/universidades | Instituição | R$5–15 por aluno | ECA e consentimento dos pais |

Sequência: 0–9 meses B2C + painel clínico grátis; 6–18 cobrar painel; 12–24 corporativo; 24+ operadoras e, com compliance, farma.

## 6. Monetização de dados
| Modelo | Viável? | Condição principal |
|---|---|---|
| Venda de dado anonimizado/agregado | Com condições | Anonimização comprovada, limiar mínimo de agregação, RIPD. TDAH + idade + cidade reidentifica fácil |
| Estudos RWE com farma (CEP/CONEP) | Sim, com condições | Aprovação ética, TCLE, sem controle do patrocinador na publicação |
| Relatórios agregados / benchmark | Com condições | Só agregados |
| Dados para planos de saúde | Não | Art. 11 §4º; risco de seleção de risco |
| Painel de pesquisa opt-in | Sim, com condições | Consentimento específico e revogável, separado do cuidado |
| Dados sintéticos | Com condições | Testes de memorização e reidentificação |

Recomendação: nunca vender dado individual ou reidentificável; receita de dados só via pesquisa com consentimento e CEP, ou relatórios agregados. Consultar advogado de saúde e fazer RIPD antes.

## 7. Riscos e próximas perguntas
Riscos: churn, custo do WhatsApp, enquadramento SaMD, LGPD em dados, conflito ético com médicos.
Validar: disposição a pagar e tempo de uso; se clínicos leem o relatório; se lembretes viram ruído; aceitação de compartilhar dados; B2B vs. B2C.

## Fontes principais
Conitec PCDT TDAH 2022; Baumel et al. JMIR 2019 (jmir.org/2019/9/e14567); Mohr et al. JMIR 2011; Anvisa RDC 657/2022; LGPD (planalto.gov.br, lei 13.709); tabela de preços Meta (developers.facebook.com/docs/whatsapp/pricing); App Store Tiimo/Numo; ChoosingTherapy (Inflow); Lifestack (Tiimo); MobileTime (Spilo); Mercado&Consumo (Luzia); Aurum (LGPD art. 11–13).

---
# Etapa 2: Modelo de negócio

## Canvas
| Bloco | Conteúdo |
|---|---|
| Segmentos | Adultos com TDAH; psicólogos e psiquiatras; depois empresas |
| Proposta de valor | Secretária no WhatsApp, sem app nem conta; acompanhamento ativo, sem culpa; resumo ao clínico com consentimento; pt-BR, R$, Pix |
| Canais | Recomendação clínica, conteúdo e comunidades TDAH, Wrapped compartilhável, aliado familiar |
| Receitas | Assinatura B2C, SaaS clínico, depois B2B corporativo |
| Custos | WhatsApp + LLM + infra (~R$4,60 por ativo/mês em escala), trials não convertidos, aquisição, equipe, jurídico |

## Modelo de entrada (revisado 07/12/2026: trial em vez de freemium permanente)
- **Por que mudou:** com a cobrança da Meta desde out/2026, um usuário grátis com teto de 30 mensagens custa ~R$1,15/mês. Com 5% de conversão, cada pagante carrega ~19 grátis (~R$22), e a contribuição fica negativa a R$24,90. Ver "Ponto de equilíbrio" abaixo.
- **Trial de 14 dias:** acesso completo ao Premium; no fim, assina (Pix ou cartão) ou o bot encerra com uma mensagem gentil e oferece voltar quando quiser. Meta de conversão: ≥ 20% [validar no piloto].
- **Grátis residual (opcional):** só se for muito limitado, por exemplo até 10 mensagens do bot por mês (lembrete diário único). Com esse teto a conta fecha, mas exige ~51 mil grátis ativos para empatar com equipe. Usar como canal de reativação, não como produto.
- **Premium R$24,90/mês ou R$199/ano:** ilimitado, quebra de tarefa IA, relatório ao clínico, pré-consulta, rotinas, body doubling, metas, Google Agenda, aliado, Wrapped. Cancelamento por uma mensagem. Testar R$29,90 (equilíbrio cai de ~1.460 para ~1.160 pagantes com equipe).
- **Plano Clínico R$99/mês:** painel, resumos, exportação, até 30 pacientes. Grátis até o mês 9; paciente vinculado ganha trial de 30 dias e 50% no primeiro mês do Premium.

## Canal clínico sem violar o CFM
Clínico é cliente, nunca afiliado: sem comissão, bônus ou participação. Código de vínculo serve só para compartilhar dados. Benefício vai ao paciente. Sem dose nem diagnóstico. Validar com advogado e código do CFP.

## Receitas em sequência
| Meses | Fonte |
|---|---|
| 0–9 | B2C Premium; painel clínico grátis (conversão 5%, 50–150 clínicos) |
| 6–18 | Cobrança do Plano Clínico (40% convertem) |
| 12–24 | Corporativo/Wellhub R$3–8 por colaborador |
| 24+ | Operadoras e pesquisa RWE com CEP |

## Unit economics [premissas, revisado 07/12/2026]
Preço R$24,90; receita líquida ~R$22,40 (10% de impostos e taxas); custo variável ~R$4,60 (WhatsApp ~R$3,80); custo de trials perdidos ~R$0,70 por pagante/mês; contribuição ~R$17 por pagante (68%); churn 8%/mês; LTV de contribuição ~R$215; CAC ~R$60; LTV/CAC ~3,6.

## Ponto de equilíbrio (planilha custos_MVP_WhatsApp.xlsx, aba Equilibrio)
| Modelo | Contribuição por pagante a R$24,90 | Pagantes para empatar, fixo enxuto R$1,5 mil (sem salários) | Pagantes para empatar, com equipe R$25 mil |
|---|---|---|---|
| Freemium com teto de 30 msgs | −R$4,07 | não fecha | não fecha |
| Freemium com teto de 10 msgs | R$9,23 | ~165 (+ ~3,1 mil grátis) | ~2.710 (+ ~51 mil grátis) |
| **Trial de 14 dias** | **R$17,09** | **~90** | **~1.460** |

- A R$29,90 o trial dá ~R$21,60 de contribuição e o equilíbrio com equipe cai para ~1.160 pagantes.
- 60 clínicos no Plano Clínico (~R$5,3 mil líquidos/mês) reduzem o equilíbrio com equipe para ~1.150 pagantes.
- Conclusão: lançar com trial de 14 dias; o custo do WhatsApp por pagante cabe no preço, o que não cabe é sustentar grátis permanente em volume.

## Canal corporativo e Wellhub
- **Contrato direto por elegível (R$3–8 por colaborador/mês):** o custo não inviabiliza. Só quem ativa gera custo (~R$4,60). A R$5 por elegível, o contrato só dá prejuízo com ativação acima de ~97%; com ativação típica de 5–20%, a margem fica em R$3,60–4,30 por elegível. Um contrato de 1.000 elegíveis com 10% de ativação deixa ~R$4 mil/mês; ~6 contratos desse porte cobrem a equipe.
- **Wellhub:** o modelo de pagamento a apps não é público (para academias é por check-in, com valor por plano). Se o repasse for por usuário ativo, precisa ser de pelo menos ~R$5,14 por ativo/mês só para cobrir o custo variável; a R$6, a margem é ~R$0,77 por ativo, e seriam ~32 mil ativos para cobrir a equipe. Hoje, portanto, o Wellhub só fecha se o repasse por ativo for bem acima do custo.
- **Como viabilizar o Wellhub:** (1) negociar piso por ativo ou modelo por elegível; (2) baixar o custo por ativo: mais respostas por botão em uma mensagem só, agrupar lembretes em resumo diário, plano "corporativo leve" com teto de mensagens, desconto por volume da Meta em utilidade; (3) usar o Wellhub como topo de funil para converter em Premium individual ou em contrato direto com a empresa; (4) entrar depois de ter evidência de engajamento (D30) do piloto, que é o que dá poder de negociação.

## Política de dados
Faz: consentimento granular e revogável, RIPD, minimização (não guardar áudio), criptografia, exportação e exclusão, só agregados com limiar no B2B, pesquisa só com CEP/TCLE.
Nunca: vender dado individual ou reidentificável, dados a planos para seleção de risco, dado individual ao empregador, farma controlando publicação, publicidade com dado de saúde, treinar modelos de terceiros com conversas.

## Premissas a validar
Disposição a pagar R$24,90 (e teste a R$29,90); conversão do trial ≥20% e churn ≤8%; D30 com vs. sem clínico; clínicos leem e pagam; custo real por ativo; lembretes viram ruído?; CAC por canal; parecer jurídico; aceitação de compartilhar dados; interesse B2B.


_Atualizado em 07/12/2026: custos do WhatsApp após a mudança da Meta de out/2026, modelo de entrada com trial, ponto de equilíbrio e canal corporativo/Wellhub. Números detalhados e editáveis em custos_MVP_WhatsApp.xlsx._

---

# Etapa 4: Aprofundamentos (07/12/2026)

_Resumo executivo das pesquisas. Textos completos, com todas as fontes, em `/mnt/project-files/pesquisa/`: racional_vertentes.md, vertente_1.md a vertente_7.md, evidencias_clinicas.md e concorrentes.md. Ajustes do MVP (plataforma, API não oficial, custo, agenda, preço) estão na seção 13 do etapa3_planoMVP.md._

## 4.1 Plataforma x WhatsApp
WhatsApp + plataforma faz sentido como destino, não como ponto de partida. MVP só no WhatsApp, com página web mínima (Wrapped, histórico e resumo do clínico por link). Se mais de 30% abrirem o link toda semana, a plataforma gamificada com trilhas de microlições de TCC vira V2.

## 4.2 Disposição a pagar no Brasil
- **Contra:** o brasileiro paga pouco por app; R$29,90 fica perto de Netflix e Spotify; lembrete parece algo que "o celular já faz"; o público TDAH assina, esquece e cancela com raiva (churn alto).
- **A favor:** quem tem diagnóstico já gasta pesado (Venvanse R$200–400/mês, terapia R$400–1.000). Com indicação do clínico, o app vira "parte do tratamento".
- **Leitura:** venda direta a R$29,90 converte mal; com indicação, R$19,90–29,90 é plausível. Cliente-alvo: adulto recém-diagnosticado, classe B, que paga particular. Anual parcelado e Pix ajudam. O preço se descobre no piloto (A/B R$19,90 x R$29,90).

## 4.3 Benefício comprovado: o que a evidência sustenta e o que não se pode alegar
**Hoje o app não tem benefício comprovado, e não se pode dizer que reduz medicação.**

O que a literatura mostra (detalhes e referências em pesquisa/evidencias_clinicas.md):
- **TCC para TDAH adulto** é a melhor evidência não farmacológica: Safren 2010 (RCT, N=86, d=0,60; respondedores 67% x 33%), Solanto 2010 (N=88), meta-análise Knouse 2017 (g=0,65). A Cochrane (Lopez 2018) concorda na direção, mas com certeza baixa. O app imita partes da TCC (planejamento, quebra de tarefa, gestão de tempo), mas **não é TCC** e os efeitos não se transferem.
- **TCC pela internet:** Nasri 2023 (N=104) teve efeito contra tratamento usual (d=0,42), mas não superou controle ativo, o que sugere que estrutura e acompanhamento já ajudam.
- **Lembretes por SMS** melhoram adesão a medicação em doenças crônicas no curto prazo (Thakkar 2016: 16 RCTs, de ~50% para ~68%; Vervloet 2012).
- **Estudo mais próximo do nosso caso é brasileiro e negativo:** FOCUS ADHD (Carvalho 2023, N=73), app com registro de medicação, sem ganho de adesão (com efeito teto). Deve ser discutido com honestidade com os clínicos.
- **Evidência fraca ou inexistente:** coaching (estudos pequenos), body doubling (nenhum ensaio controlado em adultos), gamificação (não moderou adesão, Six 2021), aliado familiar e relatório ao clínico (só modelo teórico de accountability, Mohr 2011). Retenção de apps de saúde mental em 30 dias: ~3,3% (Baumel 2019).
- **Redução de medicação:** nenhum estudo em adultos. Só Pelham 2014 em crianças (N=48, ambiente controlado), não extrapolável.

**Frases seguras:** "ajuda a organizar sua rotina e lembrar compromissos", "apoia o tratamento indicado pelo seu profissional", "complementa, não substitui, o tratamento", "lembretes são estratégia usada em tratamentos estruturados para TDAH".
**Nunca dizer:** que reduz medicação, que trata TDAH, que melhora sintomas, que substitui terapia. Além de propaganda enganosa, pode enquadrar como dispositivo médico (Anvisa) e levar paciente a largar o remédio.
**Caminho para a prova:** medir no piloto (ASRS, WFIRS, AAQoL, adesão) e depois estudo com universidade e comitê de ética. O arquivo de evidências traz 12 perguntas prontas para psicólogos e psiquiatras.

## 4.4 Concorrentes a fundo
Os 5 principais para este produto no Brasil: **Tiimo, Numo, Spilo (Luzia), Zapia e Meta AI/Muse nativo do WhatsApp.**

| | Tiimo | Numo | Spilo (Luzia) | Zapia | Meta AI/Muse |
|---|---|---|---|---|---|
| Adesão | 500 mil usuários e 50 mil pagantes (ago/2024); "+1 milhão" (2025) | Não divulgada | Luzia: 40 mi no BR | +8 mi usuários, 30% BR | 1 bi MAU global |
| Churn / queixas | Preço, notificação que não chega, cobrança pós-trial, IA fraca | Preço, cancelamento difícil, bugs | Sem dados | Saiu do WhatsApp [I] | n/a |
| Nota BR | 4,8 (5,4 mil aval. iOS) | 4,0 (29 aval.) | n/a | [verificar] | n/a |
| pt-BR / R$ | Sim / R$15–120,90 | Não / R$28,90–39,90 | Sim / grátis | Sim / ~US$10 | Sim / grátis |
| WhatsApp | Não | Não | Sim | Conector | Nativo |
| Foco TDAH | Sim | Sim | Não | Não | Não |

**Principal concorrente direto: Tiimo.** Único com foco em TDAH, pt-BR, preço em R$ e tração local; App do Ano de iPhone 2025 da Apple, provavelmente a primeira indicação de psicólogos [I].
**Substituto mais perigoso: "não fazer nada"** (alarme, Google Agenda, Meta AI/Muse grátis dentro do WhatsApp).
- **Meta Muse (atualizado 07/12/2026):** agente pessoal da Meta, anunciado nos EUA em set/2026 e no Brasil em 03/12/2026 (app, muse.ai e WhatsApp; grátis no dia a dia). Na prática ainda aparece só para parte dos usuários [I]. Executa tarefas e é proativo, mas é generalista: sem cobrança escalonada com tom para TDAH, sem sequência, aliado, check-ins ou relatório clínico. **É substituto grátis, não concorrente direto.** Ameaças: lembrete no WhatsApp vira commodity e a Meta controla o canal. Resposta: posicionar como "acompanhamento para TDAH recomendado pelo seu psicólogo", acelerar o piloto clínico, PWA de reserva e testar o Muse na prática para ver se cobra de forma proativa. Detalhes em pesquisa/concorrentes.md.
- **Onde ganhamos da Tiimo:** sem app (WhatsApp), lembrete que insiste, áudio em português, medicação e humor, aliado, relatório ao clínico, trial de 14 dias com cancelamento fácil.
- **Onde perdemos:** visual do dia, widgets e relógio, marca e confiança, plano grátis, risco de plataforma.
- **Correção:** o Numo não é brasileiro (Mindist, Inc., origem ucraniana; app só em inglês).
- **Risco nº 1 novo:** os termos do WhatsApp Business de 15/01/2026 proíbem provedores de IA na API; o Brasil está protegido só por medida preventiva do Cade (confirmada em 04/03/2026, inquérito em curso) [verificar]. Luzia e Zapia já migraram para app próprio. Precisa de parecer jurídico e plano B (PWA, SMS/RCS).
- **Posicionamento:** "a secretária que insiste e acompanha o tratamento", não "organizador com IA", porque organizar e lembrar está virando função grátis. O canal de psicólogos é o fosso: nenhum dos 5 vende pelo clínico.

## 4.5 Públicos além do TDAH
O núcleo (lembrete que cobra, check-in, sequência, aliado) serve a qualquer pessoa que precisa manter um hábito com alguém acompanhando. Modelo: o profissional paga por aluno e repassa como parte do serviço; argumento: aluno engajado renova o contrato. Mesmo motor, duas "vitrines" (tom clínico e sensível x tom energético). Começar por **um** público. Avaliação completa na seção 4.6.

## 4.6 Aproveitamento: produto lateral e vertentes

### Racional do produto lateral (fitness)
- **Tese:** personal trainers e coaches já cobram aluno à mão pelo WhatsApp; o motor automatiza essa cobrança e gera comunidade (grupos por profissional, ranking leve, desafios de 21 dias).
- **Realidade de mercado:** os apps de personal (MFIT, Mobitrainer, Welltrainer, Nexur) custam R$40–100/mês com alunos ilimitados, e o Mobitrainer já tem agente de WhatsApp com IA (R$69,90). A faixa R$49–149 fica no teto do que o personal já paga pelo sistema inteiro.
- **Custo:** a ~R$4,60 por aluno ativo, plano ilimitado não fecha. Cobrar por aluno ativo (ex.: R$10) ou por desafio/turma com teto.
- **Evidência:** aderência melhora, mas modestamente (SMS e atividade física d=0,38 em passos/dia; megaestudo da Nature: 9–27% mais idas à academia; ir com um amigo +35%, o que reforça o aliado; bônus por voltar depois de faltar, o que reforça a sequência sem culpa).
- **Leitura:** fitness serve como **laboratório barato do motor**, não como fonte de caixa. Maior ganho: obriga a construir antes a parte "profissional configura e acompanha", que o plano clínico também precisa. Maior risco: dividir o foco de um fundador sozinho.

### Avaliação por vertente (um subagente por vertente)

| # | Vertente | Auxilia o TDAH? | Fit com o motor | Monetiza mais rápido? | Custo mais baixo? | Risco | Nota |
|---|---|---|---|---|---|---|---|
| 5 | Psicólogos, coaches de TDAH e TOs (tarefa entre sessões) | **Sim**, é o próprio canal B2B2C | **Sim**, quase tudo serve | Parcial (decide rápido, mas já paga software R$50–250) | Não (jurídico mais caro; ganho no CAC) | Alto, mas é o risco do próprio TDH | **8** |
| 4 | Concurseiros, vestibulandos e mentores de estudo | **Sim**, como canal e validação | **Sim**, melhor fit | Parcial (pelo mentor sim, pelo aluno não) | Parcial (sem dado de saúde) | Concorrência copia rápido | **7** |
| 3 | Nutricionistas | Parcial/Sim (ensaio do fluxo LGPD, ponte com TDAH e compulsão) | Sim (IA não pode prescrever dieta) | Parcial (Dietbox, WebDiet já têm WhatsApp) | Não (mais mensagens e fotos) | Ética CFN, transtorno alimentar | **6** |
| 1 | Fitness (personal e assessorias de corrida) | Parcial (valida o motor, pouco caixa e canal) | Sim | Parcial (ciclo curto, preço baixo) | Parcial | Foco dividido | **5** |
| 2 | Fisioterapia (exercício em casa) | Parcial (ensaia profissional + dado de saúde) | Sim (falta vídeo e escala de dor) | Parcial (R$8–15/paciente [I]) | Parcial | Anvisa se orientar conforme dor; COFFITO 619/2025 | **5** |
| 6 | Pais de crianças com TDAH e escolas | Sim como canal, se entrar pelo adulto | Parcial (nunca falar com a criança) | Não | Não | Alto (LGPD art. 14, ECA) | **5** |
| 7 | RH e bem-estar corporativo (NR-1) | Parcial, hoje distrai | Parcial | Não (ciclo longo) | Não | LGPD com empregador, foco | **4** |

**Destaques por vertente**
- **5. Psicólogos/TOs:** 616.817 psicólogos no CFP (out/2026). Os softwares de consultório (PsicoManager R$89–149, Web Psi R$79,90–199,90) cuidam da agenda; ninguém acompanha o paciente entre sessões [I]. Adesão à tarefa de casa na TCC se associa a melhor resultado (Kazantzis 2016, g=0,79, correlação). Modelo provável: profissional usa grátis, paciente paga. Parceria com software de consultório é atalho. TOs e neuropsicólogos são o encaixe mais exato.
- **4. Concurseiros:** mesmo problema de função executiva, sem dado de saúde, e porta para adultos com TDAH não diagnosticados [I]. Mentor autônomo paga por turma (ex.: R$99 até 15 alunos [I]). Conteúdo-ponte sobre TDAH mede a passagem para o TDH.
- **3. Nutricionistas:** o guia de fiscalização do CFN (nov/2026) vê com ressalva dieta feita só por formulário + WhatsApp; a Res. 760/2023 não permite consulta 100% assíncrona. Evitar sequência ligada a peso.
- **1. Fitness:** teste com 3 assessorias e 5 personais online, R$10 por aluno ou R$149 por desafio de 30 dias, marca neutra separada.
- **2. Fisioterapia:** evidência de lembrete em reabilitação é fraca (efeito em 6 de 17 estudos, quase sempre comparecimento). Pós-operatório e idoso com familiar aliado são nichos interessantes.
- **6. Pais:** entrar só pela rotina do adulto ("modo família"), sem dado da criança nem nome de medicamento. Critério: se 30% dos pais pedirem o modo para si, vira canal oficial.
- **7. RH:** só como etapa 2, por parceria com consultorias de SST que vendem adequação à NR-1, com dados apenas agregados.

### Recomendação de aproveitamento
1. **Agora:** vertente 5 (já é o plano clínico do TDH) e vertente 4 como canal sem dado de saúde, cada uma com teste de 45 dias e critério de corte.
2. **Depois do piloto:** fitness (1) como laboratório do painel do profissional, com marca separada; nutrição e fisioterapia (3 e 2) para reaproveitar o fluxo de consentimento.
3. **Só com time ou parceiro:** pais (6) e RH (7).
4. **Regra de corte comum:** congelar a vertente se menos da metade dos profissionais pagar o 2º mês ou se o suporte passar de ~20% da semana do Joel.

---

# Etapa 6: Caso BeConfident e go-to-market (07/12/2026)

_Plano completo, com fontes: `/mnt/project-files/pesquisa/go_to_market.md`. Briefing e fases: `etapa5_briefingMVP.md`. Arquitetura: `arquitetura/motor_arquitetura.md`. Telas: `telas/`._

## 6.1 Caso de referência: BeConfident
**O que é:** tutor de inglês 100% IA, sem professor humano, que funciona no WhatsApp (áudio e chamadas) e em app próprio.
**Números:** ~160 mil pagantes, ~3 milhões de usuários, ARR acima de US$10 milhões (Prosus, fev/2026); faturamento de ~R$60 milhões em 2025 (Seu Dinheiro); pré-seed de ~R$2,5 milhões liderado pela Latitud (2024); Série A de R$85 milhões da Prosus, avaliação ~R$530 milhões. Quatro cofundadores.
**Como ganha dinheiro:** só assinatura. Lucro vem de zero humano no processo, anual pago adiantado (caixa e menos churn) e muitos pagantes que usam pouco. Não divulgam custos nem se usam a API oficial.
**Confirmado x a verificar:** os números acima têm fonte pública. Anual parcelado 12x ~R$40, trial de 7 dias iniciado no WhatsApp, SEO/GEO de cauda longa e streaks vieram da pesquisa do projeto e não foram reconfirmados [verificar].

### Estratégias deles que vamos usar
| Estratégia da BeConfident | Como aplicar na Tê | Quando |
|---|---|---|
| Anual parcelado como preço âncora | Mostrar primeiro "12x R$16,58" (anual R$199), com o mensal R$24,90–29,90 ao lado | Piloto (A/B de preço) |
| Trial que começa na própria conversa | Link ou anúncio abre o WhatsApp e o trial de 14 dias começa sem cadastro; aviso antes de acabar e cancelamento por mensagem | MVP |
| Zero humano no fluxo diário | Tudo automatizado; humano só no protocolo de crise e no suporte | MVP |
| Usuário puxa a conversa, poucos lembretes pagos | Um check-in por dia + teto inteligente; o resto sob demanda | MVP |
| SEO/GEO de cauda longa | 12 artigos em pt-BR com perguntas reais ("como organizar rotina com TDAH", "lembrete no WhatsApp para remédio") revisados por psicólogo | Semanas 1–16 |
| Streaks e relatório de progresso | Sequência sem culpa ("5 de 7"), resumo semanal e Wrapped | MVP e V2 |
| Escolha de persona/mentor | Escolher o tom da Tê (calma, direta, animada) | V2 |
| App como seguro do WhatsApp | PWA com push desde o piloto, como plano B contra os termos da Meta | Piloto |
| Diferenciação por formato, não por recurso | Contra a Tiimo: "secretária que insiste no WhatsApp" em vez de "agenda visual num app" | Posicionamento |
| Tração antes de dinheiro | Levantar pré-seed só depois do piloto, com coortes D30 e conversão | Semana 16+ |

**O que não se transfere:** saúde exige LGPD com dado sensível, protocolo de crise com humano e marketing sem promessa de resultado. Expandir para outros países como eles fizeram não é trivial. Para o investidor, isso é barreira de entrada, não fragilidade.

## 6.2 Go-to-market: resumo
**Tese:** canal clínico primeiro, conteúdo depois, mídia paga por último. Com contribuição de ~R$17–21 por pagante, o CAC precisa ficar abaixo de ~R$60–80 para o retorno caber em 3–4 meses.

**Posicionamento e taglines:**
- "A secretária no WhatsApp que lembra por você, e insiste com carinho."
- "Sem app. Sem culpa. Só o próximo passo."
- "Do 'esqueci' ao 'fiz'."
- A política de anúncios da Meta veda texto que insinue condição de saúde de quem lê (ex.: "Você tem TDAH?") [verificar].

**Canais por fase:**
| Fase | Canais | Sem |
|---|---|---|
| Semanas 1–8 (pré-lançamento) | Lista de espera, convites a psicólogos/TOs/neuropsicólogos, mentores de concurso (marca separada), vídeos "tela do WhatsApp" 3x/semana, SEO | Mídia paga, influência paga |
| Semanas 9–16 (piloto clínico) | Psicólogos, indicação ("INDICAR" com mês grátis a partir da semana 11), 15 criadores usando grátis sem pedir post | Mídia paga |
| Após o "go" | Influência paga, Meta Ads Click-to-WhatsApp (teste de R$500; só escala se CAC ≤ R$80), parcerias com clínicas e cursinhos, Wellhub | — |

**Loops de viralização (em ordem):** 1) profissional que traz vários pacientes; 2) indique um amigo com mês grátis (convite sem citar TDAH); 3) templates de rotina compartilháveis e desafio de 21 dias na vertente de concurso; 4) Wrapped e aliado familiar na V2, com consentimento duplo. Meta de K-fator na escala: 0,2–0,3 [I].

**Influência:**
- **Queremos:** nano e micro criadores adultos com TDAH que falam da própria experiência com nuance; criadores de estudo e concurso; psicólogos divulgadores só com conteúdo educativo, sem pagamento ligado a indicação.
- **Não queremos:** promessa de cura, "TDAH é superpoder" sem nuance, venda de diagnóstico ou teste.
- **Custo (BrandLovrs 2024):** nano R$250–2.500 por 1 Reels + 3 Stories; micro R$1–5 mil. Modelo: afiliado com cupom, embaixadores, conteúdo co-criado. O guia do CONAR 2026 exige #publi visível no início e torna o anunciante corresponsável.
- Nenhum perfil brasileiro foi confirmado em fonte; o plano traz um processo de 4 horas para montar a lista de 40.

**Cuidados:** não instalar o pixel da Meta em páginas sobre TDAH ou de triagem (revela dado de saúde) [I, confirmar no parecer]; nenhum depoimento sobre efeito clínico; pagar psicólogo por conteúdo é zona cinzenta para o parecer jurídico.

**Métricas-alvo:** CAC por canal (UTMs de ponta a ponta antes da semana 9), payback combinado ≤ 4 meses, conversão trial→pago ≥ 10% (meta 20%; referência RevenueCat 2026: ~20–23% na América Latina para trials com cartão; o da Tê é sem cartão, então a meta é exigente).

## 6.3 Como chamar atenção de investidores
- **Tese:** TDAH adulto subdiagnosticado e tratado do próprio bolso, WhatsApp-first, canal clínico como fosso, motor multi-vertente, e a BeConfident como prova de que consumidor brasileiro paga assinatura no WhatsApp.
- **Objeção "e o Muse?":** o Muse é um agente generalista que executa tarefas; a Tê é acompanhamento de hábito para TDAH que entra pelo consultório. O que defende: canal clínico, relatório consentido, tom sem culpa e dados de adesão que a Meta não terá. Se o Muse virar padrão, ele educa o mercado para "assistente no WhatsApp", e o plano B de canal (PWA) protege a base.
- **Métricas que vão pedir:** retenção M3, dias ativos por semana, CAC payback, % de planos anuais, conversão do trial, custo por ativo, e como o risco da Meta está coberto.
- **Quem procurar (nomes confirmados em fonte):** Latitud, Canary, Vox Capital, DNA Capital, BR Angels, Eretz.bio (Einstein), Afya, Kaszek. Positive Ventures, Saúde Ventures, Kortex e Aggir [verificar].
- **Objeção previsível:** fundador sozinho. Ter um plano crível de cofundador técnico ou de growth, ou conselheiros nomeados (psiquiatra, neuropsicólogo, ex-executivo de app de assinatura).
- **Quando:** deck v0 e lista de 30 investidores na semana 13; pedir dinheiro só depois da decisão da semana 16. O esqueleto do pitch de 10 slides está no go_to_market.md (seção 7.5).

## 6.4 Top 5 ações desta frente
1. Landing com lista de espera e frases seguras, revisada pelo advogado junto com o parecer (semana 1).
2. 20 convites a psicólogos, TOs e neuropsicólogos (semana 1); kit do profissional pronto até a semana 7.
3. Primeiro lote de 6 vídeos "tela do WhatsApp" (as telas em `telas/` servem de base).
4. Calendário de SEO com 12 artigos de cauda longa.
5. UTMs e códigos de origem de ponta a ponta antes da semana 9.
