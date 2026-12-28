# Design

## Context

- O desenho aprovado pelo Joel está em `docs/superpowers/specs/2026-12-27-bora-junto-design.md`. Este change só traduz as regras dele em requisitos e cenários; nada além do que está lá.
- Hoje a identidade é `(canal, telefone)` na tabela `usuarios`, e não há login nem API para o portal. A ADR 0028 deixou login e API de fora.
- As guildas medem a meta diária sobre todas as tarefas da pessoa, inclusive as privadas. Por isso não são ampliadas: `GUILDAS_ATIVAS` continua desligada e o desafio é um módulo próprio.
- O portal (`portal/`) já tem os componentes visuais, mas ainda com dados de exemplo.

## Goals / Non-Goals

**Goals**

- Entrar só com e-mail, sem senha, e sem depender do WhatsApp.
- Criar desafio, convidar por link e marcar o dia pela web.
- Garantir que tarefa privada nunca apareça para outra pessoa, em nenhum canal.
- Manter tudo atrás de flag, desligado por padrão.

**Non-Goals**

- Sessão ao vivo, canais WhatsApp e Muse, retrospectiva e cobrança automática. Ver "Fora do escopo" em `proposal.md`.

## Decisions

### Entrada por link de e-mail (ADR 0029)

- Link de uso único, com 15 minutos de validade. Só o resumo do segredo fica no banco.
- Abrir o link mostra um botão de confirmar; só o botão gasta o link, para leitores automáticos de e-mail não o consumirem.
- Reenviar só depois de 60 segundos, e o envio anterior deixa de valer. Antes disso a API responde 202 neutro e não envia.
- E-mail normalizado (espaços e maiúsculas) antes de comparar: `Ana@Exemplo.com ` e `ana@exemplo.com` são a mesma conta.
- Limite de pedidos por e-mail e por origem. A resposta é a mesma exista ou não a conta.
- Sessão em cookie `__Host-tehia` (`HttpOnly`, `Secure`, `SameSite=Lax`), validade de 30 dias, revogável em Conta.
- Escrita na API exige `Origin` igual a `WEB_URL_BASE` e `Content-Type: application/json`. Respostas de `/api/*` vêm com `Cache-Control: no-store`.

### Mesma origem

- O portal chama `/api/*` na mesma origem, e o Next.js repassa ao FastAPI (`API_INTERNA`). A API fica só na rede interna, salvo as rotas já públicas.
- O IP real vem do cabeçalho nomeado em `WEB_CABECALHO_IP`, que a borda sobrescreve. Sem ele não há limite por IP.

### Conta da web

- Conta da web é uma linha de `usuarios` com `canal='web'` e telefone nulo. Telefone nulo não entra em nenhum envio do WhatsApp: as listagens do worker filtram telefone preenchido.
- Juntar com o WhatsApp é entrega 4 e fica fora deste change.

### Dia ativo e pontos

- `desafios` nunca lê tarefa, pontos ou dias: recebe só a resposta "sim ou não" da consulta de dia ativo.
- A consulta une conclusões de tarefa privada, marcações e o "Fiz" de sessão (sessão é entrega 3).
- O dia nasce quando algo é feito, sem depender do fechamento noturno.

### Desafio

- Assuntos em lista fechada no código. Nome automático ("Leitura · ana · 21 dias"), sem campo de texto livre em nenhuma tabela do grupo.
- Meta do grupo em inteiros: `(membros × duração × 3 + 4) // 5`, que equivale a 60% arredondado para cima. Com 5 pessoas em 21 dias, são 63.
- Total de dias ativos do grupo só aparece com 4 ou mais participantes.
- Contra pista: dia ativo de tarefa privada entra no total do grupo no dia seguinte.
- Convite com token derivado de segredo, id e versão do convite; o banco guarda só o resumo. Trocar o link (ao remover alguém) invalida o anterior.
- Primeiro desafio criado é grátis, até 4 pessoas. Do segundo em diante, nasce aguardando liberação pelo Joel, com comando de operação; até liberar, não aceita entrada (409 `aguardando_liberacao`). Liberação repetida não muda nada. O grátis vale uma vez por conta (`desafios_gratis`).
- Saída e remoção: o que a pessoa tinha somado vai para `dias_de_quem_saiu`, sem ligação com ela, e o total não cai. As datas marcadas vão para `dias_guardados`, para ela não perder dias ativos. Apagar a conta apaga essas datas e o registro do grátis.
- Próxima rodada: participante do desafio repetido entra sem link; se o link da nova rodada foi trocado, recebe 404.
- Travas: criar, convidar e entrar travam pessoa e depois desafio, sempre nessa ordem, para evitar corrida.

## Risks / Trade-offs

- **Comparação do total com o feed em grupo pequeno.** Mitigado pelo mínimo de 4 participantes. O limite está escrito no desenho e não é resolvido aqui.
- **E-mail que não chega.** Reenvio após 60 segundos; o anterior deixa de valer. Sem outro canal de entrada no MVP.
- **Termo e privacidade sem revisão jurídica.** Texto precisa de revisão antes de publicar.
- **Flags desligadas por padrão.** Nenhum comportamento novo chega a produção sem `WEB_ATIVA` e `DESAFIOS_ATIVOS` ligadas.

## Migration Plan

1. Integrar as correções prontas (`fix/meta-sim-e-digitos`, `fix/concluir-sem-horario`) e rodar a suíte com as duas.
2. Migrações `0025_contas_web` e `0026_desafios`. Reversíveis; `downgrade` testado no banco de teste.
3. Publicar com `WEB_ATIVA` e `DESAFIOS_ATIVOS` desligadas. Ligar só no teste, com a oferta combinada à mão.
4. Para voltar atrás: desligar `DESAFIOS_ATIVOS` e `WEB_ATIVA`. O código fica, sem ser usado.

## Open Questions

- Provedor de e-mail transacional: barato, trocável por porta, sem receber conteúdo de tarefa. Contratar depende do ok do Joel.
- Revisão jurídica do termo e da política de privacidade.
- Publicação em produção, merge na `main` e deploy dependem do ok do Joel.
