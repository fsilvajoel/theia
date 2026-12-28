# Tasks

Desmarcado: nada disto foi implementado nesta mudança de texto. Marcar só com teste no repositório ou prova em ambiente real.

## 1. Retrospectiva: regras e rotas (frente F1 e F2)

- [ ] 1.1 Função pura que monta os dados do cartão e o texto, com testes de privacidade (texto e horário privados não aparecem).
- [ ] 1.2 Migração `0029_cartao_desafio` e rota de autorização `POST /api/desafios/{id}/cartao/autorizar`.
- [ ] 1.3 Rotas `GET .../cartao` e `GET .../cartao.png`: 404, 409 `ainda_nao`, 422 e 429.
- [ ] 1.4 Renderizador nos dois formatos, com apelidos longos e 10 nomes cabendo.
- [ ] 1.5 Flag `RETROSPECTIVA_ATIVA` e `RETROSPECTIVA_SITE`: desligada responde 404; sem `DESAFIOS_ATIVOS` a aplicação não sobe.

## 2. Retrospectiva: tela (frente F3)

- [ ] 2.1 Lógica da tela: autorização, opções, prévia e texto equivalente, em `portal/`.
- [ ] 2.2 Conferir prévia, compartilhamento e "Baixar imagem" no celular.

## 3. Cobrança: regras e rotas (frente F4)

- [ ] 3.1 Migração `0030_cobrancas` e porta `PaymentPort` com adaptador falso.
- [ ] 3.2 Criar cobrança: gravação antes da chamada, chave de repetição, validade de 24 horas.
- [ ] 3.3 `settle(charge_id, payment)`: só libera com aprovado, BRL, 2990 centavos e referência nossa.
- [ ] 3.4 Cenários com provedor falso: assinatura válida, errada e ausente; aviso repetido e simultâneo (Postgres real); valor errado; pago vencido; pago após liberação manual; desafio apagado; consulta falhando.
- [ ] 3.5 Apagar conta zera os vínculos e não chama o provedor. CPF não aparece em banco nem em log.
- [ ] 3.6 Flag `COBRANCA_ATIVA`: exige `DESAFIOS_ATIVOS` e as três variáveis do Mercado Pago; sem elas a aplicação não sobe.

## 4. Mercado Pago (frente F5)

- [ ] 4.1 Adaptador `MercadoPagoPayments` em `adaptadores/pagamento`, com testes contra o cliente HTTP simulado.
- [ ] 4.2 Rota `POST /pagamentos/aviso/mercadopago`: 200, 401, 413 e 500 para reenvio.
- [ ] 4.3 Conferência periódica pelo worker, a cada 15 minutos, e comandos `listar pendências` e `estornar <código>`. [CONFERIR NA INTEGRAÇÃO]
- [ ] 4.4 Tela de pagamento: "Já paguei", QR e copia e cola sem guarda (frente F6).
- [ ] 4.5 Conferir com o ambiente de teste do provedor: um pagamento de ponta a ponta.
- [ ] 4.6 Conferir com um Pix real de R$ 29,90 e a devolução dele, com o ok do Joel.

## 5. Texto e guia (frente F7)

- [ ] 5.1 Revisão jurídica e contábil do termo: cartão, autorização do apelido, cobrança, provedor e devolução.
- [ ] 5.2 Confirmar no painel do provedor: conta de pessoa física, tarifa, teste e devolução.
- [ ] 5.3 Dono cria as credenciais de teste e cadastra as variáveis no Coolify.
- [ ] 5.4 Ligar `RETROSPECTIVA_ATIVA` e `COBRANCA_ATIVA` uma por vez, com o ok do Joel, seguindo `docs/deploy/bora-junto.md`.
