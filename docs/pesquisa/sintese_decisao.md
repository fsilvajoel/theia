# Síntese para decisão: o que muda e o que permanece

*11/12/2026. Revisão crítica de meu_assessor.md, riscos_oportunidades.md, acompanhamento_tdah.md, concorrentes.md (removido, no git), evidencias_clinicas.md, go_to_market.md, racional_vertentes.md, etapa3_planoMVP.md e etapa5_briefingMVP.md. Três pontos foram conferidos hoje na fonte original (detalhes no Anexo A). Legenda: **[I]** = inferência minha; **[conf.]** = conferido na fonte hoje; **[não conf.]** = não consegui conferir. Onde está escrito "recomendo", a decisão é do Joel.*

---

## 1. Veredito

A base do produto se mantém: secretária no WhatsApp, lembrete que insiste sem culpa, nenhum dado de saúde no piloto e psicólogo como canal. O que muda é o que vem depois do piloto. A regra do WhatsApp sobre saúde não proíbe tudo, porque depende do que a lei manda. Mesmo assim, o caminho mais seguro é tirar do WhatsApp **remédio, humor e escalas**, inclusive na API oficial, e levar isso para uma página web própria. As escalas clínicas saem do piloto. O Meu Assessor mostra que "organizar pelo WhatsApp" já tem dono pago. Por isso a diferença precisa ser **provada em teste** (insistência, reentrada, tom) antes de virar argumento de venda.

---

## 2. O que MUDA

| # | Antes → Agora | Por quê | O que fazer |
|---|---|---|---|
| 1 | Check-in de remédio e humor **dentro do WhatsApp** na fase 2 (etapa3 3.1; etapa5 fase 3) → **fora do WhatsApp**, numa página web própria com consentimento, ou adiado | A política do WhatsApp (23/09/2026) proíbe "enviar ou solicitar informações relacionadas à saúde" **se a lei aplicável proibir** mandar esses dados a sistemas sem requisitos reforçados [conf.]. Vale para a API oficial também. Não é uma proibição geral: se ela atinge o Brasil, depende de parecer | Recomendo deixar o padrão "saúde fora do WhatsApp" até o parecer. O WhatsApp só leva o link e o lembrete |
| 2 | Medir ASRS, WFIRS e AAQoL antes e depois do piloto (etapa3 13.7; etapa5 fase 3; evidencias_clinicas) → **fora do piloto** | São dados de saúde. A WFIRS não tem validação brasileira. As licenças não estão confirmadas. Pela CFP 31/2022, escala é "teste psicológico" (ver item 6). Pacientes e profissionais não gostam de escala semanal (Sibley 2026) | No piloto, medir uso, tarefa e satisfação. Escalas, só num estudo com comitê de ética (CEP), em página web e sob o profissional |
| 3 | "A NICE recomenda lembretes" usado como apoio ao núcleo do produto → **a NICE recomenda lembrete para tomar o remédio**, não lembrete de tarefa | O texto da NG87 1.9.4 fala em "visual reminders **to take medication** regularly (for example, apps, alarms…)" e em grupos de pares [conf.] | Não citar a NICE como apoio a lembrete de tarefa. Paradoxo: o apoio institucional mais forte é para a função que está fora do piloto |
| 4 | "Os termos da Meta proíbem provedores de IA" (concorrentes; etapa3) → a proibição só vale **quando a IA é a função principal**, e quem decide é a Meta; há exceção por país [conf.] | Em 2026 a Meta tentou cobrar mensagens de chatbots de IA como mensagem de marketing. O Cade viu nisso descumprimento e mantém multa de R$ 250 mil por dia (abr/2026) [conf.]. O caso ainda não foi julgado no mérito | Incluir na planilha de custos um cenário em que cada mensagem de IA custa como marketing (~US$ 0,0625; valor [não conf.] na fonte primária). Pedir ao advogado se "secretária com IA" entra como "função principal" |
| 5 | A Tehia "ganha" do concorrente com check-in de remédio, humor e relatório clínico (concorrentes; go_to_market) → **no piloto, essa vantagem não existe** | Essas funções foram adiadas. No piloto, a diferença é só insistência, reentrada sem culpa, tom e simplicidade | Fazer o teste de 30 min no Meu Assessor e no Muse antes de afirmar que "ninguém insiste" |
| 6 | "O produto entrega a escala e mostra o escore ao profissional" (acompanhamento) → **não basta** | Pelos arts. 8 e 10 da CFP 31/2022, escala, inventário e questionário são testes de uso privativo do psicólogo. Pelo art. 12, usar teste desfavorável ou "não avaliado" no SATEPSI (sistema do CFP que avalia testes) é falta ética, salvo em pesquisa [conf.]. A regra vale para o psicólogo, não para a empresa nem para o médico [I]. Não achei o status da ASRS no SATEPSI [não conf.] | Antes de qualquer painel com escalas, consultar o SATEPSI e o advogado |
| 7 | Concorrência = Tiimo, Numo, Spilo, Zapia, Muse → **entra o Meu Assessor como substituto mais parecido** | Está na API oficial, tem apps, cobra 12x R$ 29,90 e diz ter 350 mil usuários [empresa]. Ele mostra que dá para operar IA na API oficial no Brasil [I] | Posicionar como "insiste sem culpa, poucas funções, feita para TDAH". Testar R$ 19,90 contra R$ 29,90, como já previsto |
| 8 | Frase segura do GTM: "Lembrete do remédio que seu médico prescreveu" → **suspensa no piloto** | Contradiz a regra de não ter dado de saúde | Tirar a frase da landing e dos roteiros até a fase 2 |

**Documentos que ficaram desatualizados:** etapa3 (seções 3.1, 4.1, 4.2 e 13.7), etapa5 (fase 3, linhas 5 e 6 da seção 5.1, semana 15), evidencias_clinicas ("Desenho de desfechos", licença do ASRS como "livre para fins não comerciais"), concorrentes ("proíbem provedores de IA"; "onde ganha da Tiimo") e acompanhamento_tdah (itens 8 e 10, além da linha "lembretes de tarefa – NICE" da tabela, que exageram). O nome também varia entre Tê, Téia e Tehia.

---

## 3. O que PERMANECE

- WhatsApp primeiro, sem app; o canal fica atrás de uma interface (porta) para poder trocar de API ou ir para a página web (PWA).
- **Nenhum dado de saúde** na fase não oficial; nunca alegar que trata, melhora sintoma ou reduz remédio.
- Até 3 toques (Fiz / Adiar / Hoje não), teto inteligente, reentrada sem culpa. A pesquisa nova reforça: quem tem TDAH responde notificação mais devagar e de forma irregular (Sankesara 2025), e SMS genérico perde efeito com o tempo (Nordby 2022).
- Protocolo de crise fixo sem IA (CVV 188, SAMU 192); áudio descartado.
- Psicólogo como canal principal, sem comissão; trial sem cartão e cancelamento por mensagem.
- Meta D30 ≥ 30% e conversão mínima de 10%; um produto só, com as vertentes congeladas.
- Lista do "Nunca": dose, diagnóstico, escala com ponto de corte, gamificação punitiva.

---

## 4. Em aberto: decisão do Joel ou do advogado

**Advogado (incluir no parecer):**
1. A condição da política do WhatsApp sobre saúde se aplica no Brasil? A LGPD (art. 11) ou a regra de telemedicina do CFM contam como "requisito reforçado"?
2. Uma "secretária com IA" é "IA como função principal" nos termos da Meta (seção 4.7)? Qual a situação atual da exceção Brasil/Cade?
3. Recrutar usuários "com TDAH" já torna o cadastro um dado sensível? E o texto livre "tomar Ritalina 8h" escrito pelo próprio usuário?
4. Um painel com escalas e o papel do psicólogo usuário (CFP 31/2022 e SATEPSI; CFM 2.314/2022 art. 10, telemonitoramento).

**Joel (recomendações, não decisões):**
5. Na fase 2: lembrete e registro de remédio numa página web, ou adiar? *Recomendo* web, opcional, depois do parecer.
6. Recrutar como "TDAH" ou como "quem esquece e adia"? *Recomendo* a segunda forma no piloto, enquanto o ponto 3 estiver em aberto [I].
7. Preço frente ao Meu Assessor. *Recomendo* manter o A/B R$ 19,90 contra R$ 29,90 e não baixar antes de ter dado.
8. Aliado familiar no MVP (a etapa3 13.4 diz sim; a etapa5 diz V2). *Recomendo* V2.

---

## 5. Ferramentas de acompanhamento priorizadas

**Pode já no piloto (sem dado de saúde)**

| Prioridade | Ferramenta | Base | Custo |
|---|---|---|---|
| 1 | Lembrete escalonado + teto + reentrada sem culpa | Núcleo; SMS genérico se desgasta, lembrete amarrado a ação funciona melhor (Baixa/Moderada) | Já previsto |
| 2 | "Quando?" amarrado a um evento ("quando chegar em casa…") | Intenção de implementação ("se X, então Y"): g=0,31 em crianças; em adultos com TDAH, lembrar por evento falha menos que por horário (Baixa) | 1 pergunta a mais |
| 3 | Quebra de tarefa + versão "mínima aceitável" | Ingrediente da TCC (Solanto); usuários preferem (Chen 2026) | Baixo |
| 4 | Revisão semanal só de tarefas (o que fiz, 1 a 3 prioridades) | "Planejamento e cronogramas" no PCDT (protocolo do Ministério da Saúde) e CADDRA (consenso) | Baixo |
| 5 | Hora de sair (Agenda, só leitura) | Dor central; sem estudo | Já previsto |
| 6 | Lembrete de hábito sem registro (deitar, desligar tela, caminhar) | Sono e exercício têm algum efeito, mas não sobre o TDAH em si | Baixo |
| 7 | Métricas de uso + 2 a 4 perguntas de satisfação | Desfecho principal do piloto | Baixo (conferir licença se usar a escala SUS) |
| 8 | Microconteúdo genérico revisado por psicólogo | Psicoeducação só teve efeito na avaliação do clínico; não alegar | Médio |

**Só depois (consentimento destacado + API oficial + página web própria + parecer)**
Lembrete e registro de remédio (o que tem mais apoio: NICE 1.9.4); check-in de humor opcional e não semanal; registro de efeitos adversos e diário de sono (NICE 1.8.2 e 1.8.17); resumo pré-consulta ou relatório ao profissional escolhido pelo paciente; aliado familiar com consentimento dos dois; grupo de pares moderado; ASRS-6/18 e AAQoL **só aplicadas pelo profissional**, com licença e com o SATEPSI conferido.

**Não fazer**
Escala com nota de corte ou interpretação automática; quiz "descubra se tem TDAH"; escala de sintomas semanal obrigatória; WFIRS (sem validação no Brasil), CAARS 2 (comercial) e BDEFS (89 itens, licença); qualquer dado de saúde na API não oficial; conselho sobre dose; IA conduzindo crise; ranking ou gamificação punitiva; body doubling (companhia virtual para fazer tarefa) ou mindfulness com promessa de efeito.

---

## 6. Riscos e oportunidades (top 5)

| Riscos | Oportunidades |
|---|---|
| 1. **Canal e custo da Meta**: banimento na fase 1; regra de "IA como função principal"; possível cobrança de mensagem de IA como marketing | 1. **Nicho TDAH sem dono no WhatsApp em pt-BR** (Meu Assessor, Spilo, Zapia e Muse são generalistas) |
| 2. **Virar commodity**: Meu Assessor (pago, maduro) e Muse/Spilo (grátis) | 2. **Insistência gentil + reentrada sem culpa** como marca, se o teste confirmar que os outros não fazem |
| 3. **Retenção**: referência de 3,3% em D30; resposta irregular é traço do TDAH | 3. **Simplicidade** contra 140 funções: primeiro lembrete em menos de 1 minuto |
| 4. **Regulatório de saúde**: política do WhatsApp, LGPD art. 11, SaMD (software como dispositivo médico, Anvisa), CFP. Atinge o roadmap da fase 2 | 4. **Ponte com o psicólogo** (resumo pré-consulta em página web): nenhum concorrente vende pelo clínico |
| 5. **Fundador sozinho** e dispersão (vertentes, funções) | 5. **Cobrança honesta** (trial sem cartão, cancelar por mensagem), contra as queixas da Tiimo e o "teste que cobra" do Meu Assessor |

---

## 7. Próximos passos (em ordem)

1. **Esta semana:** fazer o teste de 30 min do Meu Assessor (é reembolsável) e, se estiver liberado, do Muse. Roteiro em meu_assessor.md, seção 7. Registrar se insistem, se aceitam adiar e como tratam a volta depois de dias sumido.
2. Mandar ao advogado as 4 perguntas da seção 4, junto com o parecer já previsto.
3. Atualizar os documentos desatualizados (seção 2) e o openspec: escalas fora do piloto; remédio e humor marcados como "web, depois do parecer".
4. Pôr no piloto as ferramentas 2, 3 e 4 da tabela 5 ("quando?", versão mínima, revisão semanal). São baratas e sem dado de saúde.
5. Incluir na planilha de custos o cenário "mensagem de IA cobrada como marketing" e reavaliar a hipótese H6 (custo por ativo).
6. Definir por escrito os desfechos do piloto (uso, tarefa, satisfação) e assinar os critérios de decisão antes de abrir as coortes.
7. Só se a fase 2 for usar escalas: consultar o SATEPSI e as licenças (ASRS em Harvard, AAQoL) e planejar o CEP.

---

## Anexo A: o que foi conferido na fonte (11/12/2026)

| Afirmação | Resultado | Fonte |
|---|---|---|
| Política do WhatsApp proíbe dados de saúde | **Conferido, com ressalva importante.** Texto: "Don't use WhatsApp for telemedicine or to send or request any health related information, **if applicable regulations prohibit** distribution of such information to systems that do not meet heightened requirements…". É condicional. Atualização de 23/09/2026. Vale para toda a plataforma Business, inclusive a API oficial | whatsappbusiness.com/policy (versões en e pt-br) |
| "Produtos médicos e de saúde" é setor proibido | **Conferido, mas mal interpretado antes.** A lista da seção 4 proíbe "buying, selling, promoting… regulated or restricted goods and services". Trata de comércio de produtos, não de um serviço de organização [I]. Não impede o produto por si só | idem |
| Termos da Meta contra provedores de IA | **Conferido.** Seção 4.7: a proibição vale "quando elas forem a funcionalidade principal (em vez de incidental ou auxiliar)", "a critério exclusivo" da Meta, com exceção para "determinados países" (a lista não foi aberta). Atualização de 23/09/2026 | facebook.com/legal/Meta-Terms-for-WhatsApp-Business-Platform |
| Cade e cobrança de mensagens de IA | **Conferido em parte.** O Cade manteve a multa diária de R$ 250 mil porque a Meta tentou classificar os chatbots como mensagem de marketing cobrada por mensagem (publicado em 23/04/2026). O valor de US$ 0,0625 por mensagem e a situação em dezembro ficaram **[não conf.]** | gov.br/cade (notícia da multa diária) |
| CFP 31/2022 | **Conferido.** Art. 8: o uso profissional de testes é privativo do psicólogo. Art. 10: testes incluem escalas, inventários e questionários. Art. 12: usar teste desfavorável ou "não avaliado" é falta ética, exceto em pesquisa. Art. 13: em caso de dúvida, a CCAP classifica o instrumento como "teste" ou "não privativo". Art. 4: o psicólogo pode usar instrumentos não psicológicos como fonte complementar. O status da ASRS no SATEPSI ficou **[não conf.]** | DOU 16/12/2022, PDF em ses.sp.bvs.br |
| NICE NG87 1.9.4 | **Conferido.** Recomenda "visual reminders to take medication regularly (for example, apps, alarms, clocks…)" e grupos de pares; recomendação de 2018, baseada em evidência e na experiência do comitê. Diretriz com última atualização em 24/11/2026. **Não trata de lembrete de tarefa** | PDF oficial da NG87 |

Não foram conferidos de novo (confiar no que dizem os arquivos de origem, com as marcações deles): números de concorrentes, estudos clínicos (Ostinelli, Sibley, Biederman etc.), licenças do ASRS, da AAQoL e da WFIRS, RDC 657 e CFM 2.314.
