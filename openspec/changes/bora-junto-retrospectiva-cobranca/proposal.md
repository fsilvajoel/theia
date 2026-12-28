# Proposal

## Why

As partes 1 e 2 do Bora junto (`bora-junto-mvp` e `bora-junto-canais`) entregaram conta, desafios, sessões e canais. Faltam duas coisas para o desafio fechar o ciclo: uma imagem para compartilhar ao fim, e a cobrança automática dos desafios pagos, que hoje é combinada à mão por Pix. Base: `docs/superpowers/specs/2026-12-28-retrospectiva-design.md`, `docs/superpowers/specs/2026-12-28-cobranca-design.md` e o contrato `docs/superpowers/plans/2026-12-28-bora-junto-parte3.md`. Autoridade de produto: `docs/superpowers/specs/2026-12-27-bora-junto-design.md`.

## What Changes

- Cartão de retrospectiva ao fim do desafio: PNG em 1080×1920 e 1080×1080, com texto equivalente. Só mostra o que a regra de privacidade libera.
- Autorização por desafio para o apelido aparecer no cartão. Vem desligada.
- Cobrança de R$ 29,90 por Pix, pelo provedor de pagamento, com liberação automática depois da confirmação do provedor.
- Aviso de pagamento assinado, com consulta ao provedor antes de liberar.
- Conferência periódica das cobranças abertas e botão "Já paguei", com limite de uso.
- Comandos de operação para listar pendências e estornar.
- Flags desligadas por padrão: `RETROSPECTIVA_ATIVA` (exige `DESAFIOS_ATIVOS`) e `COBRANCA_ATIVA` (exige `DESAFIOS_ATIVOS` e as três variáveis do Mercado Pago).
- Termo de uso, guia de publicação e esta mudança atualizados.

## Capabilities

### New Capabilities

- `retrospectiva-cartao`: cartão de retrospectiva, autorização do apelido e formatos.
- `cobranca-pix`: cobrança por Pix, aviso do provedor, liberação, casos fora do caminho e devolução manual.

### Modified Capabilities

Nenhuma em `openspec/specs/`, que está vazio. A mudança `bora-junto-canais` não é alterada.

## Impact

- Módulos: `modulos/desafios` (regras do cartão), `modulos/cards` (desenho), `modulos/cobranca` (regras da cobrança), `adaptadores/pagamento` (Mercado Pago), `apps/api` (rotas), `apps/worker` (conferência e operação), `portal/` (telas).
- Banco: migrações `0029_cartao_desafio` (após `0028`) e `0030_cobrancas` (após `0029`).
- Privacidade: CPF e CNPJ vão ao provedor e não são guardados. O termo cita o cartão, a autorização do apelido e a cobrança. Precisa de revisão jurídica e contábil.
- Provedor: nenhuma chamada real nesta mudança. O adaptador é testado com um falso.

## Fora do escopo

- Cartão de crédito, boleto, assinatura, Pix Automático, cupom, preço variável, split, saldo na Tehia e nota fiscal automática.
- Foto, texto livre, moldura escolhida, vídeo ou animação no cartão.
- Postar em rede social pela Tehia, página pública do resultado ou envio pelo WhatsApp ou pelo Muse.
- Retrospectiva de ano, de várias rodadas ou do Meu espaço.
- Devolução automática nos casos anômalos.
- Qualquer coisa de crise. A guarda existente fica como está.
