# Design

## Context

- Motivação e escopo: ver `proposal.md`. Requisitos: ver `specs/`.
- **Ainda não há código no repositório.** A base (W0–W1, `docs/etapa8_implementacaoMVP.md`: onboarding, comandos, crise, captura por texto/áudio, agendador com 3 toques, check-in) está prevista, mas não implementada. Esta mudança **depende da base** e se apoia nela.
- Stack e decisões vigentes: Python/FastAPI, Postgres no Supabase (ADR 0009), fila Procrastinate (ADR 0010), LLM via OpenRouter (ADR 0011), transcrição com Groq (ADR 0012), módulos por agregado com portas (ADRs 0002–0008), Evolution API atrás da porta do canal.
- Calendário: inscrições em 26/12, desafio de 02/01 a 22/01/2027, congelamento de funcionalidades em 20/12 para o que entra no dia 1.

## Goals / Non-Goals

**Goals:**
- Entregar em ondas alinhadas ao calendário do desafio, para que nem tudo precise estar pronto em 02/01.
- Manter o domínio sem conhecer o canal: nenhuma regra de pontos, guilda ou plano sabe se a pergunta virou enquete ou botão.
- Regras de pontos, sequência, ranking e plano em funções puras e testáveis, sem IA.

**Non-Goals:**
- Painel web completo do usuário. Só a página de ranking, só de leitura.
- Antifraude além do ranking com teto. Pontos continuam autodeclarados.
- Integração de pagamento.

## Decisions

### 1. Entrega em ondas
| Onda | Prazo | Conteúdo |
|---|---|---|
| **P0** | 20/12 (congelamento) | perguntas com opções (enquete + reserva), captura encaminhada, peso e pontos, meta pelo histórico, resumo noturno, turma com vagas, cutucada de convite para o desafio (atrás de flag até 24/12; se não ficar pronta, link `wa.me` fixo) |
| **P1** | 07/01 | card do dia 7; bateria do dia (opcional, atrás da flag `bateria_ativa`) |
| **P2** | 08/01 | apelido, guildas, ranking no WhatsApp e na web, cutucada de guilda |
| **P3** | 13/01 | oferta do dia 14, planos (regras de acesso), card do dia 21 |

Alternativa considerada: tudo para 02/01. Descartada porque a base ainda não existe e o prazo é de cerca de 3 semanas.

### 2. Módulos por agregado
Novos módulos: `captura`, `pontuacao`, `desafio`, `guildas`, `cutucada`, `cards`, `planos`. Cada um tem casos de uso como orquestradores (ADR 0008) e consulta os outros por interface (ADR 0006). A porta do canal ganha `perguntar(destino, pergunta_id, texto, opcoes)` e o evento de entrada `RespostaOpcao(pergunta_id, indice)`.

### 3. Enquete como pergunta padrão no canal não oficial
O adaptador da Evolution envia uma enquete de escolha única (`sendPoll`) e escuta a atualização de voto. Cada pergunta é registrada (`perguntas`: id, usuário, id da mensagem no canal, opções, criada_em, expira_em, respondida_em). O número digitado resolve contra a pergunta aberta mais recente da pessoa.
- Alternativa: botões e listas na conexão não oficial. Descartada por serem instáveis e não aparecerem no iPhone.
- **Primeiro passo da P0 é um teste de viabilidade** do voto da enquete na Evolution (o voto chega? com que atraso?). Se falhar, a reserva numérica vira o padrão, sem mudar o domínio.

### 4. Encaminhada detectada pelo metadado da mensagem
O adaptador marca `encaminhada=True` quando o payload traz `contextInfo.isForwarded` ou `forwardingScore > 0`. O domínio só recebe o texto e a marca, nunca o remetente original.

### 5. Uma chamada de IA por captura
Uma única chamada (OpenRouter, saída JSON validada por schema) devolve a lista de tarefas com `descricao`, `quando` (ISO 8601 calculado a partir de "agora" em America/Sao_Paulo, enviado no prompt) e `peso` (1, 3 ou 5). Se o JSON vier inválido, é feita uma nova tentativa; se falhar de novo, a Tehia pede para a pessoa reescrever. O protocolo de crise roda antes, por palavras-chave.

### 6. Pontuação como livro-razão
- `pontos_eventos` (usuário, tarefa, pontos, dia_local) com unicidade em `tarefa`, o que garante que cada tarefa conte uma vez.
- `dias` (usuário, dia_local, meta, bateria nula ou baixa/média/cheia, pontos, na_meta).
- `sequencias` (usuário, atual, maior, coringa_usado_semana, resgate_usado_em).
- **Fechamento do dia:** job periódico da Procrastinate às 23h55 locais calcula `na_meta`, aplica o coringa e abre o resgate. É uma função pura `fechar_dia(estado, dia) -> estado`, coberta por testes de tabela.
- **Meta sugerida:** `max(3, round(media_7d * fator))`, com fator 0,6 (baixa), 1,0 (média) e 1,1 (cheia). Sem histórico, a sugestão é 10.

### 7. Ranking por consulta SQL
Uma visão calcula, para os últimos 7 dias, `dias_na_meta` e `media(min(pontos/meta, 1))` por membro. Não há tabela de ranking, então não há o que dessincronizar.

### 8. Página de ranking no próprio FastAPI
A rota `GET /g/{token}` gera HTML no servidor (Jinja), só de leitura e sem login, exposta pelo Cloudflare Tunnel. O token é aleatório, com 22 caracteres ou mais.
- Alternativa: o portal Next.js (branches `router/portal-*`, ainda não integrados). Descartada para esta fase por adicionar dependência de deploy; o portal pode consumir a mesma consulta depois.

### 9. Cards com Pillow
A imagem 1080×1920 é gerada em memória com Pillow, usando um template de fundo da marca (`docs/marca/`) e fontes empacotadas. É enviada pela porta do canal e não é gravada em disco permanente.
- Alternativa: HTML com Chromium headless. Descartada por deixar o container mais pesado e lento no homeserver.

### 10. Links da cutucada
- Para o amigo escolher o contato: `https://wa.me/?text=<texto codificado>`.
- Dentro do texto, o link para entrar: `https://wa.me/<numero_tehia>?text=ENTRAR%20<codigo>`.
- Códigos de 6 caracteres em base32 sem caracteres ambíguos. A tabela `convites` guarda quem convidou (atribuição).

### 11. Política de acesso central
Uma função pura `pode(usuario, recurso, agora) -> bool` considera, nesta ordem: participante dentro do período do desafio → tudo liberado; plano completo válido → tudo; senão, a regra do grátis. A tabela `planos` (usuário, tipo, valido_ate) é ativada manualmente (SQL até o painel existir, em janeiro). Todos os módulos consultam só essa função.

### 12. Turmas
A tabela `turmas` (inicio, vagas, limite_onboarding_dia) tem a turma 1 em 02/01 com 150 vagas. A `fila_espera` guarda quem chegou depois. A data e as vagas são configuráveis por tabela SQL até o painel existir (janeiro, ADR 0014).

## Risks / Trade-offs

- [Voto da enquete não chega ou atrasa na Evolution] → teste de viabilidade no primeiro dia; reserva numérica sempre aceita.
- [Banimento do número com o pico viral] → teto por turma, onboarding em lotes, só opt-in, cutucada enviada pelo usuário, número reserva aquecido (etapa 8).
- [A IA erra a data de uma encaminhada] → data absoluta sempre exibida na confirmação; nada é salvo sem confirmação.
- [Bateria do dia confundida com dado de saúde] → não é dado de saúde, é percepção do usuário; opcional, com consentimento de um toque, sem comentário clínico, fora do card e do ranking, apagada ao fim da fase.
- [Usuário infla pesos ou define meta baixa] → meta mínima de 3, ranking com teto de 100% por dia e baseado em dias na meta. Aceitamos que os pontos são autodeclarados.
- [O prazo não cabe porque a base ainda não existe] → ondas P0 a P3. Se a P0 atrasar, a bateria já está na P1 (a meta segue só pelo histórico); o primeiro corte é a enquete (fica a numeração).
- [Custo de IA com usuários grátis] → áudio e encaminhada só no premium depois do desafio; limite diário de chamadas por usuário (base).

## Migration Plan

- Migrações Alembic (SQLAlchemy 2) novas e aditivas, sem alterar tabelas da base.
- Cada onda fica atrás de uma chave (`guildas_ativas`, `cards_ativos`, `bateria_ativa`, `enquete_ativa`). Até o painel existir (janeiro, ADR 0014), as chaves ficam em variável de ambiente ou tabela SQL de configuração. Desligar a chave é o rollback, sem novo deploy da base.
- [a revisar] Dados mantidos após 22/01 com consentimento (decisão de 11/12); a regra de apagar os dados da fase está em revisão. Hoje, o apagamento prometido no termo inclui `dias.bateria`, convites e guildas de quem não migrar.

## Open Questions

- Visual final dos cards (cores, ilustração da Tehia): depende da escolha da versão da personagem em `docs/marca/`, sem efeito no comportamento.
- Textos finais das cutucadas e do aviso de guildas liberadas: serão revisados no beta da W2 (17–20/12).
