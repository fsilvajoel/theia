# Design

## Context

- A autoridade de produto é o desenho de 27/12; os detalhes vêm dos planos 3 e 4. Onde o código diverge, vale o código (ver "Divergências").
- Regra que atravessa tudo: tarefa privada e resposta de sessão nunca chegam a outra pessoa.

## Goals / Non-Goals

**Goals:** fazer junto ao vivo; marcar pelo canal que a pessoa já usa; uma conta só por pessoa; atalho no celular.

**Non-Goals:** ver "Fora do escopo" em `proposal.md`.

## Decisions

- **Sessão sem conexão permanente.** O portal consulta a cada 15 s. O relógio sai da hora do servidor (`server_now`), não do aparelho.
- **Uma sessão vigente por desafio**, garantida por trava e índice parcial no banco.
- **"Fiz" de sessão grava dia ativo**, no dia do início, e nunca marca ponto.
- **Aviso por e-mail.** O worker reserva o aviso do dia, confirma a transação e só então envia; falha não é repetida.
- **WhatsApp e Muse usam os casos de uso de `desafios`.** No WhatsApp, só número de pergunta aberta marca; texto livre nunca.
- **Aceite do Muse com versão.** As ferramentas de desafio exigem vínculo com aceite de versão `2026-12-28` ou posterior.
- **Ligar o número exige três passos:** código na web, "1" no WhatsApp e confirmação logada com o final do número. Fica a conta do WhatsApp se ela tem cadastro; senão, a da web.
- **Juntar não tem volta.** A regra por tabela está em `adaptadores/banco/account_merge_rules.py`, e um teste falha se uma coluna de pessoa ficar sem regra.
- **Service worker mínimo:** guarda só a página de sem internet, para nada pessoal ficar no aparelho.

## Divergências entre documentos e código

- O desenho (seção 6) prevê "link para a web" para entrar em sessão pelo WhatsApp e pelo Muse. O comando `DESAFIO` e as ferramentas do Muse não mandam esse link. Não está especificado aqui.
- O plano 3 não diz que sair de uma sessão gasta o aviso do dia; o código faz isso.
- O desenho não trata de portal instalável; a capacidade vem do código (a ADR 0028 previa o portal instalável e deixou o service worker fora daquela decisão).

## Risks / Trade-offs

- **Junção errada de contas.** Mitigada pelos três passos; testar com dois cadastros próprios antes de ligar a flag.
- **WhatsApp não oficial.** A web funciona sem ele.
- **E-mail, WhatsApp, Coolify e celular reais não têm prova no repositório.** Ficam abertos em `tasks.md`.

## Migration Plan

Publicar com as flags desligadas e ligar uma por vez, conforme `docs/deploy/bora-junto.md`. Voltar atrás é desligar as flags na ordem contrária.

## Open Questions

- Mandar o link da sessão pelo WhatsApp e pelo Muse, ou tirar do desenho?
- Os itens marcados **[proposta]** no plano 4 (pergunta do "1", sequência, meta recalculada, Muse ao desligar) seguem abertos à revisão do Joel.
