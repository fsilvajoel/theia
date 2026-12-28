# Cobrança do desafio pago por Pix

Situação: na `main`, com as recomendações da última seção, atrás de `COBRANCA_ATIVA` desligada. Nenhuma conta criada no provedor; ligar depende das decisões do dono (guia em [bora-junto.md](../../deploy/bora-junto.md), seção 11).
Autoridade: `2026-12-27-bora-junto-design.md`. Consulta a provedores: **28/12/2026**.

## 1. Intenção [proposta]

Hoje quem cria paga R$ 29,90 por Pix combinado à mão e o dono libera por comando. A proposta é cobrar e liberar sozinho, sem perder o caminho manual.

### Objetivos [proposta]

1. Mostrar o Pix na tela do desafio e liberar em segundos após o pagamento.
2. Nunca liberar sem confirmação do provedor, nem liberar ou cobrar duas vezes.
3. Guardar o mínimo; trocar de provedor sem mexer no desafio.

### Não objetivos [proposta]

Cartão, boleto, assinatura, Pix Automático, cupom, preço variável, split, saldo na Tehia e emissão automática de nota. **Dado de cartão nunca é recebido nem guardado.**

## 2. Abordagens [proposta]

| Abordagem | Prós | Contras |
|---|---|---|
| **A. Cobrança Pix por API, na tela da Tehia** | Automática, valor fixo, aviso e consulta | Integração e rota pública; alguns provedores pedem CPF |
| B. Página de pagamento do provedor | Menos tela; o CPF pode ficar só com o provedor (a confirmar) | Sai da Tehia; pode oferecer cartão se mal configurada |
| C. Continuar à mão | Zero código, zero tarifa de integração | Depende do dono, demora, não escala |

**Recomendada: A**, com C como reserva. Se o teste não mostrar gente pagando (sinal da seção 10 do desenho principal), ficar em C.

## 3. Provedores (consulta em 28/12/2026) [proposta]

Parte das páginas oficiais não abriu ou não traz o detalhe. "A confirmar" = conferir no painel ou com o suporte antes de contratar. Tarifas mudam e podem ser negociadas.

| | Mercado Pago | Asaas | Efí |
|---|---|---|---|
| Tarifa por Pix de R$ 29,90 | 0,99% (≈ R$ 0,30), recebimento na hora [1] | R$ 0,99 nos 3 primeiros meses, depois R$ 1,99 (6,7%); há indício de outros valores em teste [2] | 1,19% (≈ R$ 0,36) [3] |
| Prazo para o dinheiro | Na hora nessa tarifa [1] | A confirmar | A confirmar |
| Exige CNPJ? | A confirmar (conta de pessoa física é comum) | Não: aceita pessoa física [2] | A confirmar; a tarifa por API aparece na seção de empresas [3] |
| Dados do pagador | E-mail e CPF/CNPJ [4] | Cadastro de cliente exige CPF/CNPJ [5] | Pelo padrão Pix do Banco Central, o devedor é opcional [6] |
| Prova do aviso | Assinatura HMAC em `x-signature` [7] | Token fixo em cabeçalho; sem assinatura documentada [8] | Certificado mútuo (mTLS) obrigatório por padrão [9] |
| Reentrega | A cada 15 min, depois mais espaçada [7] | Pelo menos uma vez; fila pausa após 15 falhas [8] | Até 9 novas tentativas [9] |
| Teste | Credenciais de teste [7] | Sandbox separado; pagar QR tem restrições [10] | Homologação; só confirma sozinha até R$ 10 [11] |

**Recomendado: Mercado Pago**: tem assinatura verificável, a menor tarifa e validade configurável (30 min a 30 dias) com chave contra cobrança repetida [4]. Contras: pede CPF do pagador; a tarifa e a aceitação de pessoa física precisam ser confirmadas no painel.
**Se o dono não quiser pedir CPF** e tiver CNPJ: Efí, aceitando configurar mTLS no proxy. **Se quiser começar como pessoa física com o menor atrito de cadastro:** Asaas, aceitando tarifa maior e aviso só com token.

Fontes:
[1] https://www.mercadopago.com.br/ferramentas-para-vender/link-de-pagamento (página de link de pagamento, vista só pela busca; tarifa da API a confirmar)
[2] https://www.asaas.com/precos-e-taxas e https://www.asaas.com/pix-asaas
[3] https://sejaefi.com.br/tarifas
[4] https://www.mercadopago.com.br/developers/en/docs/checkout-api-payments/integration-configuration/integrate-pix
[5] https://docs.asaas.com/reference/criar-novo-cliente
[6] https://github.com/bacen/pix-api (`openapi.yaml`, `CobSolicitada`); confirmar na API da Efí
[7] https://www.mercadopago.com.br/developers/pt/docs/your-integrations/notifications/webhooks
[8] https://docs.asaas.com/docs/sobre-os-webhooks
[9] https://dev.efipay.com.br/docs/api-pix/webhooks
[10] https://docs.asaas.com/docs/o-que-pode-ser-testado
[11] https://dev.efipay.com.br/docs/api-pix/cobrancas-imediatas

## 4. Porta trocável [proposta]

`PaymentPort`, em `shared/portas`, com quatro operações: criar cobrança Pix, consultar pagamento, conferir a assinatura do aviso e devolver. O adaptador do provedor fica em `adaptadores/pagamento`; um falso serve aos testes. O módulo `modulos/cobranca` guarda as regras e pede a liberação a `modulos/desafios` (o mesmo `release` do comando manual). `desafios` não sabe que existe provedor.

## 5. Regras [proposta]

**Criar.** Só o dono do desafio aguardando liberação. Informa o CPF, que segue ao provedor e **não é gravado nem logado**. A cobrança é gravada antes da chamada, e o id dela vai como referência externa e chave de repetição. Há uma cobrança aberta por desafio: tocar de novo mostra a mesma. Validade de 24 horas; vencida, cria-se outra. Preço fixo no servidor: 2990 centavos.

**Aviso.** Rota pública `POST /pagamentos/aviso/{provedor}`, no domínio da API (fora de `/api`, que exige origem do portal). Passos:

1. Conferir a assinatura em tempo constante. Errada: 401, sem efeito.
2. **Consultar o pagamento na API do provedor.** O corpo do aviso não decide nada.
3. Só liberar se: aprovado, em reais, valor igual a 2990 e referência de uma cobrança nossa.
4. Numa transação, travar a cobrança, marcar paga e chamar `release`.
5. Responder 200 após confirmar. Se a consulta falhar, responder 500 para o provedor reenviar.

Repetido não muda nada: a cobrança já está paga, e `release` ignora desafio já liberado.

**Aviso perdido.** O worker consulta as cobranças abertas a cada 15 minutos, e a tela tem "Já paguei" (que também só consulta), com limite de uso.

**Casos fora do caminho** (os três últimos vão para uma fila de conferência manual, sem devolução automática):

| Caso | O que acontece |
|---|---|
| Pago depois de vencida, desafio ainda aguardando | Libera; se o início passou, começa no dia (regra atual) |
| Valor diferente | Não libera; fica `divergente`; o dono devolve |
| Pago, mas o desafio já foi liberado à mão ou por outra cobrança | Marca `a_devolver` |
| Pago, mas o desafio ou a conta não existe mais | Marca `a_devolver` |
| Contestado ou devolvido em parte (cobrança aberta, vencida ou paga) | Fica `divergente`; o desafio não muda e a data do pagamento fica |
| Recusado pelo provedor (`rejected`) | Vale como cancelado: a cobrança aberta vira `vencida` |
| Segundo pagamento, com outro id, para a mesma cobrança | Nada muda; log `cobranca.pagamento_extra` só com o id externo |

## 6. Devolução e arrependimento [proposta]

Depende de **revisão jurídica e contábil**; nada aqui é afirmação de regra legal. O Código de Defesa do Consumidor prevê, no art. 49, desistência em 7 dias em compra fora do estabelecimento. Como isso se aplica a um desafio já usado é pergunta para o advogado.

- Política proposta: devolver tudo quando pedido em até 7 dias do pagamento; também quando houver cobrança em dobro ou desafio inexistente.
- Depois disso, caso a caso.
- Devolução por comando de operação (`estornar <código>`), que chama o provedor. Só fica `estornada` quando o provedor confirmar.
- Devolvido antes de alguém entrar: o desafio volta a aguardar. Com convidados dentro: o desafio continua, para não punir quem não pagou.
- Devolução aberta pelo banco ou pelo provedor (contestação) é registrada e segue a mesma regra.
- Prazos e custo de devolução de cada provedor: a confirmar. A tarifa pode não voltar, e a conta precisa de saldo.

## 7. Nota fiscal (pendência) [proposta]

Fora do escopo. Definir com contador, **antes de cobrar estranhos**: se é preciso CNPJ, qual nota, quando emitir e que dados do comprador ela exige. A resposta pode mudar o provedor e os dados guardados.

## 8. Dados novos [proposta]

| Tabela | Campos |
|---|---|
| `cobrancas` | id, desafio_id (nulo permitido), usuario_id (nulo permitido), provedor, id externo (único), valor em centavos, situação, expira_em, criada_em, paga_em, estornada_em |
| `avisos_pagamento` | provedor, id do evento (único por provedor), cobrança, recebido_em |

Situações: `criada`, `paga`, `vencida`, `divergente`, `a_devolver`, `estornada`. O código copia e cola é pedido de novo ao provedor ou guardado até vencer e apagado. **Não guardar:** CPF, nome, banco do pagador, identificador Pix completo com dados pessoais, corpo do aviso, cartão.

**Apagar a conta:** apagador novo em `montar_apagar_dados` zera `usuario_id` e `desafio_id` e tenta cancelar a cobrança aberta. Ficam valor, datas, situação e id externo, para contabilidade e devolução. Por quanto tempo: decisão com contador e advogado. O provedor guarda os dados dele, e o termo precisa dizer isso.

## 9. Segurança e privacidade [proposta]

- Credenciais e segredo do aviso só em variáveis do ambiente, nunca no repositório. Teste e produção separados.
- CPF fora de logs, rastros de erro e eventos; validação só de formato.
- Limite por conta para criar cobrança, para "Já paguei" e para consultar a tela (120 a cada 15 min); limite de tamanho no aviso.
- Recusa do provedor na criação: 422, e o log `cobranca.recusada` leva só o status HTTP.
- Cobrança de outra pessoa responde 404.
- Proxy publica só o caminho do aviso, além das rotas já públicas.
- Termo: item de preço, provedor, dados enviados (e-mail e CPF) e devolução.

## 10. Erros [proposta]

| Situação | Comportamento |
|---|---|
| Provedor fora do ar ao criar | Mensagem clara, "Tentar de novo" e o caminho manual com o código |
| Resposta perdida ao criar | A mesma chave de repetição recupera a cobrança |
| Aviso antes da gravação terminar | Impossível criar sem registro: gravamos antes; sem correspondência, 500 para reenvio |
| Aviso de outro tipo de evento | 200, ignorado |
| Flag desligada | Volta à liberação manual; avisos de cobranças abertas continuam sendo tratados enquanto houver credencial |

**Reserva manual:** `desafios_admin liberar <código>` continua igual. Ao usar com cobrança aberta, ela é cancelada.

## 11. Testes [proposta]

- Com provedor falso: assinatura válida, errada e ausente; aviso repetido e simultâneo (Postgres real); valor errado; pago vencido; pago após liberação manual; desafio apagado; consulta falhando.
- Apagar conta deixa a cobrança sem vínculo; CPF não aparece em banco nem em log.
- Ambiente de teste do provedor: um pagamento de ponta a ponta antes de ligar.
- Em produção: um Pix real pequeno e a devolução dele, com o ok do dono.

## 12. Rotas

O código está entregue; o que falta para ligar está na seção 13 e no guia de publicação.

| Rota | Resposta |
|---|---|
| `GET /api/desafios/{id}/cobranca` | 200 `Charge` |
| `POST /api/desafios/{id}/cobranca` `{document}` | 200 `Charge`; 409 `ja_liberado`; 422 `documento_invalido`; 503 `pagamento_indisponivel`; 429 |
| `POST /api/desafios/{id}/cobranca/conferir` | 200 `Charge`; 503; 429 |
| `POST /pagamentos/aviso/mercadopago` | 200; 401 assinatura; 413; 500 para reenvio |

`Charge = {state: "none" | "open" | "paid" | "review", amount_cents, copy_paste, qr_png_base64, expires_at}`. `none`: nenhuma, vencida ou criação sem resposta. `review`: divergente ou a devolver. 404 para quem não é dono e com a flag desligada.

## 13. Decisões do dono [proposta]

1. **Automatizar agora?** Recomendado: só depois de 2 pagamentos manuais de criadores.
2. **Provedor?** Recomendado: Mercado Pago, após confirmar no painel.
3. **Aceita pedir CPF na tela?** Recomendado: sim, sem gravar.
4. **Pessoa física ou CNPJ?** Recomendado: ouvir o contador antes de cobrar estranhos.
5. **Política de devolução?** Recomendado: integral em 7 dias, após revisão jurídica.
6. **Devolução automática nos casos anômalos?** Recomendado: não; manual no começo.
