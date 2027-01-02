## Decisões

- **Onde vai a linha:** no aviso de protótipo, enviado uma vez e antes do aceite. `LIGAR` já vale antes do cadastro, e um número sem aceite é absorvido pela conta da web na confirmação: a pessoa não refaz nome nem horário. Fica longe da mensagem de conclusão, que já leva a pergunta do resumo.
- **Quando aparece:** chave `ligar_whatsapp_ativo`, porta de ligação montada e `web_url_base` presente (sem endereço não há o que indicar).
- **Resumo:** com código pendente deste número, `SummaryQuestion.claim` não pergunta nem marca. Depois da confirmação, a fusão já preserva o que a conta da web tinha; se o pedido vencer ou for recusado, a pergunta volta a caber numa resposta seguinte.

## Riscos

- Quem aceita o termo antes de confirmar na web passa a ter o cadastro no número, que então sobrevive à fusão (regra atual, não alterada).
