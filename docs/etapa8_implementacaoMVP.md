# Projeto TDH: Etapa 8, fases de implementação do MVP da Tehia

_Escrito em 07/12/2026. Teste fechado até 21/12, inscrições em 26/12, Desafio em 02/01. Nome da assistente: **Tehia** (personagem em `marca/personagem/`; versão coque com lápis). Legenda: [I] inferência, [verificar] confirmar._

**Decisões:**
1. **Base em Python** (decisão do Joel, 07/12): FastAPI + PostgreSQL no Supabase (ADR 0009) + Procrastinate (ADR 0010) + Evolution API. O código é aproveitado em janeiro, trocando só o adaptador de canal pela API oficial. As escolhas de banco, fila, LLM, transcrição, observabilidade e painel seguem os ADRs 0009 a 0014 (`docs/adrs/`).
2. **Hospedagem no homeserver do Joel com Coolify** (decisão do Joel, 07/12). Detalhes em `deploy_homeserver_coolify.md`.
3. **Conversão mínima de 10%** na oferta paga do fim do Desafio (recomendação assumida).
4. Repositório: github.com/fsilvajoel/theia.

## 1. Visão das fases

| Fase | Datas | Objetivo | Critério de saída |
|---|---|---|---|
| **F1. Base do piloto** | 07–14/12 | Bot funcionando ponta a ponta no número da Tehia | 10 pessoas usando; lembrete em 3 toques, brain dump e check-in da manhã rodando sem intervenção por 24 h |
| **F2. Beta fechado** | 15–21/12 | Ajustar tom e estabilidade com 20–50 conhecidos | D3 ≥ 60% [I]; zero perda de lembrete em 48 h; suporte < 1 h/dia |
| **F3. Campanha e inscrições** | 22/12–01/01 | Encher o Desafio | 100–150 inscritos até 01/01; número sem bloqueio |
| **F4. Desafio 21 dias** | 02–22/01 | Medir retenção e disposição a pagar | D7, D14, % de lembretes respondidos, custo por ativo, conversão ≥ 10% |
| **F5. Transição** | 05–31/01 (paralelo) | Preparar a versão oficial | Meta Business verificado, parecer jurídico, núcleo em código, psicólogos para o piloto clínico |

## 2. F1, a base em 1 semana (dia a dia)

**Stack da base** (homeserver com Coolify, Docker Compose):
- **Evolution API** (conexão WhatsApp não oficial) + Redis.
- **API em Python (FastAPI)** para o webhook interno e **worker Procrastinate** para o agendador (ADR 0010; a fila mora no Postgres, sem broker).
- **PostgreSQL no Supabase** (ADR 0009), fora do homeserver; a aplicação só depende de uma URL de conexão. A fila usa conexão direta ou o pooler em modo sessão. Cópia extra a cada 6 h para R2/B2 [verificar plano do Supabase] (sem dado de saúde nesta fase).
- **LLM:** GPT-6 Luna via OpenRouter, com Gemma 4 de reserva, saída em JSON validada com Pydantic (ADR 0011). **Transcrição:** Groq `whisper-large-v3-turbo`, com Cloudflare Workers AI de reserva; áudio em memória e descartado (ADR 0012).
- **Observabilidade:** Grafana, com logs estruturados sem dado pessoal (ADR 0013).
- **Cloudflare Tunnel** só para landing e painel (o WhatsApp não precisa de webhook público).
- **Painel de controle** (ADR 0014): módulo do monólito, com API FastAPI e telas Next.js, atrás de Cloudflare Access e MFA. Configura LLM, transcrição, chaves (cifradas no banco) e gestão do bot; o protocolo de crise não pode ser desligado por ele. Na base (F1), basta a API de configuração e uma tela mínima; o restante vem depois.

Atenção: botões interativos em conexões não oficiais são instáveis [verificar]. A base usa **respostas numeradas e emojis** ("1 Fiz · 2 Adiar 15 min · 3 Hoje não"), que funcionam sempre. Botões ficam para a API oficial.

| Dia | Entregas | Joel | Claude |
|---|---|---|---|
| **Seg 07/12** | Escopo fechado; contas criadas | Comprar chip e separar celular; escolher a versão da personagem | Este plano; checklist de contas |
| **Ter 08/12** | Infra no ar: recurso Docker Compose no Coolify, Cloudflare Tunnel, chip conectado por QR, eco "oi → oi" funcionando | Preparar o Coolify e o domínio; parear o chip; criar chaves de API (LLM e transcrição) | docker-compose.yml, esqueleto da API e do worker, guia do Coolify |
| **Qua 09/12** | Banco criado (migrações em SQL); **onboarding** (aviso de protótipo, consentimento, nome, horário do check-in, até 3 metas de 2027); comandos APAGAR, PAUSAR, VOLTAR, AJUDA; **protocolo de crise fixo** por palavras-chave (CVV 188, SAMU 192) | Testar no próprio celular | Migrações SQL; código do onboarding e dos comandos; textos da Tehia |
| **Qui 10/12** | **Captura**: texto e áudio → transcrição → LLM → lista confirmada; "quebra isso" em passos; teto de tamanho e custo por chamada | Testar com 3 amigos próximos (concierge começa) | Prompts com saída JSON e exemplos; fluxo de captura |
| **Sex 11/12** | **Agendador**: tarefas do Procrastinate agendadas por lembrete e canceláveis por chave (a resposta "Fiz" cancela os toques seguintes); **3 toques** (19h, +30 min, +1 h); respostas 1/2/3; **check-in da manhã** com o plano do dia | Testar lembretes reais por 24 h | Código do worker e regras de escalonamento |
| **Sáb 12/12** | **Sequência sem culpa** ("5 de 7"), **resumo de domingo**, **teto inteligente** (2 sem resposta → reduz ritmo), tabela de eventos para métricas | Uso livre e anotar problemas | Fluxos e consultas de métricas |
| **Dom 13/12** | Endurecimento: limite de envio por minuto, fila de onboarding em lotes, backup do banco e teste de restauração, recuperação de lembretes atrasados após queda, monitor externo com alerta, número reserva aquecido | Aquecer o número reserva (conversas normais) | Checklist de estabilidade e consultas de monitoramento |
| **Seg 14/12** | **Go-live da base** com 10 pessoas; painel de operação; rotina diária de suporte | Convidar os 10 e operar | Roteiro de convite e FAQ |

**Fora da base (de propósito):** Google Agenda (vai para F5), remédio e humor, relatório ao psicólogo, aliado, Wrapped, pagamento automático, painel completo (a base só tem a configuração mínima do ADR 0014).

**Modelo de dados mínimo:** `usuarios` (telefone, nome, fuso, horario_checkin, status, consentiu_em), `metas` (até 3 por pessoa), `tarefas` (texto, origem texto/áudio, status), `lembretes` (tarefa, quando, toque 1–3, status), `eventos` (tipo, quando: enviado, respondido, fiz, adiou, hoje_nao, apagar), `custos` (chamadas de LLM e transcrição). Sem guardar áudio: transcreve e descarta.

## 3. F2, beta fechado (15–21/12)
- Ampliar para 20–50 pessoas, em lotes de até 10 por dia.
- Ajustar o tom com o retorno do **form de pesquisa de campo** (está rodando hoje) e de 3 a 5 psicólogos.
- Medir: taxa de resposta ao 1º toque, % "Hoje não", horas de suporte, custo por ativo por dia.
- Corrigir os 5 maiores atritos; congelar funcionalidades em 20/12.
- Fechar a página de inscrição e os textos da campanha.

## 4. F3, campanha e inscrições (22/12–01/01)
- 22–24/12: gravar 6 vídeos "tela do WhatsApp" com a Tehia; landing com inscrição.
- **26/12: abre a inscrição** "Chama a Tehia: Desafio 21 dias de 2027".
- A inscrição só junta nome e WhatsApp; a pessoa manda a primeira mensagem (opt-in). Onboarding em lotes de até 30 por dia.
- 24–25/12 e 31/12–01/01: só monitoramento.
- Teto de 150 pessoas (vagas limitadas, verdadeiro).

## 5. F4, Desafio 21 dias (02–22/01)
- Dia 1: escolher as metas de 2027 e quebrar em ações da semana.
- Diário: check-in da manhã, lembretes, captura.
- Domingos: resumo da semana sem culpa.
- **Dia 14 a 21: oferta paga por Pix** (A/B R$19,90 x R$29,90; anual parcelado como âncora). Decisão: conversão ≥ 10% segue; 5–10% repete com público de psicólogos; < 5% revê proposta ou preço.
- Ao fim: apagar os dados da fase, como prometido no termo, ou migrar só quem consentir para a versão oficial.

## 6. F5, transição para a versão oficial (05–31/01, em paralelo)
- Abrir a verificação do Meta Business e o número oficial; aprovar templates.
- Parecer jurídico (LGPD, termos do WhatsApp contra IA, Anvisa) e RIPD.
- Evoluir o núcleo Python (monólito modular por agregados, ADRs 0002 a 0008, no PostgreSQL do ADR 0009) com o modelo de dados definitivo e trocar o adaptador de canal pela API oficial; PWA de reserva. Confirmar a região do banco (São Paulo) por causa da LGPD [verificar].
- Iniciar a verificação do Google para a Agenda.
- Recrutar 8–15 psicólogos para o piloto clínico (fase com remédio, humor e relatório).

## 7. Custos da F1 a F4 [I]
Servidor: o homeserver do Joel (sem mensalidade); nobreak ~R$500–900 se ainda não houver [I]; VPS reserva frio ~R$30–50/mês só a partir de 26/12 [I]; domínio ~R$40/ano; chip ~R$20–40; Supabase [verificar plano; o gratuito pode bastar no piloto]; LLM + transcrição ~R$1–2 por usuário ativo/mês (ADRs 0011 e 0012 estimam bem menos: ~US$ 0,90/mês do LLM com 100 usuários e US$ 8/mês de transcrição com 2.000); sem mensalidade de WhatsApp. Total estimado até o fim do Desafio, sem o nobreak: **R$200–500**, mais o tempo do Joel.

## 8. Riscos da semana
| Risco | Plano |
|---|---|
| Joel sem tempo para programar | O Claude Code escreve o código no repositório; Joel revisa, faz o deploy pelo Coolify e testa |
| Queda de luz ou internet em casa | Nobreak, internet reserva, recuperação de atrasos, monitor externo e VPS reserva frio (ver deploy_homeserver_coolify.md) |
| Conexão não oficial cai | Alerta automático; reconectar por QR; número reserva |
| Áudio com transcrição ruim | Sempre confirmar a lista antes de salvar |
| Custo de LLM fugir | Limite por usuário por dia e registro de custo por chamada |
| Dado de saúde aparecer | A Tehia não pergunta e não registra; se a pessoa contar, responde de forma neutra |
