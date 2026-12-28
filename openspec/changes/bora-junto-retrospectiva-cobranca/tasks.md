# Tasks

Marcado: implementado, com teste no repositório; as telas também foram conferidas no navegador em 320 e 360 px, com provedor simulado. Desmarcado: depende de aparelho, do provedor real ou do dono.

## 1. Retrospectiva: regras e rotas (frente F1 e F2)

- [x] 1.1 Função pura que monta os dados do cartão e o texto, com testes de privacidade (texto e horário privados não aparecem).
- [x] 1.2 Migração `0029_cartao_desafio` e rota de autorização `POST /api/desafios/{id}/cartao/autorizar`.
- [x] 1.3 Rotas `GET .../cartao` e `GET .../cartao.png`: 404, 409 `ainda_nao`, 422 e 429.
- [x] 1.4 Renderizador nos dois formatos, com apelidos longos e 10 nomes cabendo.
- [x] 1.5 Flag `RETROSPECTIVA_ATIVA` e `RETROSPECTIVA_SITE`: desligada responde 404; sem `DESAFIOS_ATIVOS` a aplicação não sobe.

## 2. Retrospectiva: tela (frente F3)

- [x] 2.1 Lógica da tela: autorização, opções, prévia e texto equivalente, em `portal/`.
- [ ] 2.2 Conferir prévia, compartilhamento e "Baixar imagem" no celular.

## 3. Cobrança: regras e rotas (frente F4)

- [x] 3.1 Migração `0030_cobrancas` e porta `PaymentPort` com adaptador falso.
- [x] 3.2 Criar cobrança: gravação antes da chamada, chave de repetição, validade de 24 horas.
- [x] 3.3 `settle(charge_id, payment)`: só libera com aprovado, BRL, o valor da cobrança (2990 centavos) e referência nossa.
- [x] 3.4 Cenários com provedor falso: assinatura válida, errada e ausente; aviso repetido e simultâneo (Postgres real); valor errado; pago vencido; pago após liberação manual; desafio apagado; consulta falhando.
- [x] 3.5 Apagar conta zera os vínculos e não chama o provedor. CPF não aparece em banco nem em log.
- [x] 3.6 Flag `COBRANCA_ATIVA`: exige `DESAFIOS_ATIVOS` e as três variáveis do Mercado Pago; sem elas a aplicação não sobe.

## 4. Mercado Pago (frente F5)

- [x] 4.1 Adaptador `MercadoPagoPayments` em `adaptadores/pagamento`, com testes contra o cliente HTTP simulado.
- [x] 4.2 Rota `POST /pagamentos/aviso/mercadopago`: 200, 401, 413 e 500 para reenvio.
- [x] 4.3 Conferência periódica pelo worker, a cada 15 minutos, e comandos `pendencias` e `estornar <código>`.
- [x] 4.4 Tela de pagamento: "Já paguei", QR e copia e cola sem guarda (frente F6).
- [ ] 4.5 Conferir com o ambiente de teste do provedor: um pagamento de ponta a ponta.
- [ ] 4.6 Conferir com um Pix real de R$ 29,90 e a devolução dele, com o ok do Joel.

## 5. Texto e guia (frente F7)

- [ ] 5.1 Revisão jurídica e contábil do termo: cartão, autorização do apelido, cobrança, provedor e devolução.
- [ ] 5.2 Confirmar no painel do provedor: conta de pessoa física, tarifa, teste e devolução.
- [ ] 5.3 Dono cria as credenciais de teste e cadastra as variáveis no Coolify.
- [ ] 5.4 Ligar `RETROSPECTIVA_ATIVA` e `COBRANCA_ATIVA` uma por vez, com o ok do Joel, seguindo `docs/deploy/bora-junto.md`.
