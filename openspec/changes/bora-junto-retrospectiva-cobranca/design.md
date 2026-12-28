# Design

## Context

- A autoridade de produto é o desenho de 27/12. Os detalhes vêm das specs de 28/12 e do contrato da parte 3, que fixa as interfaces e vence as specs quando houver diferença.
- Regra que atravessa tudo: nenhuma leitura de tarefa (texto, horário, quantidade) entra em `desafios`, `cards` ou `cobranca`. Pontos, posição e dia ativo de outra pessoa nunca entram no cartão.
- Consulta a provedores feita em 28/12/2026. Tarifas e condições são a confirmar no painel antes de contratar.

## Goals / Non-Goals

**Goals:** gerar o cartão em um toque, com privacidade garantida por regra testável; cobrar e liberar sem liberar nem cobrar duas vezes; guardar o mínimo do pagador.

**Non-Goals:** ver "Fora do escopo" em `proposal.md`.

## Decisions

- **Cartão gerado no servidor, em memória.** Um só renderizador, `ChallengeCardRenderer`, em `modulos/cards/infra/challenge_renderer.py`, atrás da porta `ChallengeCardRendererPort`. Nada gravado em disco; sem metadados no PNG.
- **`modulos/desafios` decide o que entra.** O renderizador só desenha `ChallengeCardContent`. Quem lê o banco é `desafios`.
- **Autorização do apelido por participação.** `participacoes.aparece_no_cartao` some junto com a participação; não há apagador novo.
- **Disponibilidade:** último dia + 2, no calendário do desafio e no de quem lê (vale o mais tarde).
- **Limite de cartões:** 20 a cada 15 minutos por conta, porque desenhar gasta CPU. O desenho roda fora do laço assíncrono.
- **Cobrança gravada antes da chamada ao provedor.** A chave de repetição é o id da cobrança, enviado como `reference`. Nenhuma chamada HTTP com transação ou trava aberta.
- **Um só caso de uso de liberação, `settle(charge_id, payment)`**, usado pelo aviso, pelo "Já paguei" e pelo worker. Só libera com aprovado, BRL, 2990 centavos e referência nossa. A liberação passa pela porta sobre `ManageChallenges.release`.
- **QR e copia e cola não são guardados.** Vêm de nova consulta ao provedor.
- **`documento`, e-mail e corpo do aviso não vão a banco, log ou erro.**
- **Aviso não decide nada sozinho.** O corpo é só a pista; a decisão vem da consulta ao provedor.
- **Sem devolução automática.** Divergência e pagamento sem o que liberar vão para `review`, com comando manual.

## Divergências entre documentos e código

- O desenho de cobrança fala em "ligar a cobrança" sem dizer a ordem de flags. Vale a seção 6 de `docs/deploy/bora-junto.md`: `COBRANCA_ATIVA` por último.
- A tabela de prazos e de dados pessoais do termo não fixa prazo de guarda do registro de pagamento: fica `[A PREENCHER]` até a orientação contábil.

## Risks / Trade-offs

- **Vazamento de dado pessoal pelo provedor.** O CPF segue ao provedor por obrigação do Pix. Mitigado por não gravar e por termo claro. Revisão jurídica pendente.
- **Pagamento sem liberação.** Mitigado pela conferência periódica e pelo "Já paguei"; o caso fica em `review` se não casar.
- **Provedor não confirmado.** A escolha do Mercado Pago é recomendação, a confirmar no painel. O adaptador é trocável pela porta.
- **Cartão com apelido de quem já saiu.** Mitigado pela regra de leitura a cada pedido. A imagem já baixada não é recolhida; o termo e a tela dizem isso.
- **Pix, cartão, notificação e e-mail reais não têm prova no repositório.** Ficam abertos em `tasks.md`.

## Migration Plan

Publicar com as duas flags desligadas. Ligar na ordem do guia (`docs/deploy/bora-junto.md`, seções 6, 10 e 11): `RETROSPECTIVA_ATIVA` antes de `COBRANCA_ATIVA`, e a cobrança só depois do teste no ambiente do provedor. Voltar atrás é desligar as flags na ordem contrária. As migrações ficam.

## Open Questions

- Os itens marcados **[proposta]** nas specs de 28/12 seguem abertos à revisão do Joel, em especial as cinco decisões da retrospectiva e as seis da cobrança.
- Provedor final (Mercado Pago, Asaas ou Efí), CNPJ ou pessoa física, política de devolução e prazo de guarda do registro de pagamento dependem do dono, do contador e do advogado.
