# Tasks

## 1. Contrato e estados da ocorrência

- [ ] 1.1 Definir estado, contador e chave idempotente da ocorrência sem criar segunda fila; verificar com testes unitários de transições, repetição e limite de três envios
- [ ] 1.2 Definir o vínculo da resposta à pergunta aberta, incluindo resposta numerada de reserva; verificar com testes de tabela para 1/2/3, enquete, pergunta expirada e resposta duplicada

## 2. Respostas e cancelamento

- [ ] 2.1 Implementar as transições “Fiz”, “Adiar 15 min” e “Hoje não” no fluxo de lembrete, sem IA; verificar com testes unitários de que só “Fiz” conclui, adiamento não excede três envios e “Hoje não” encerra o dia
- [ ] 2.2 Integrar conclusão “Fiz” ao cancelamento das chaves pendentes e ao ponto de integração TD-01, sem somar pontos neste card; verificar com teste de integração que não sobra job e um retry não duplica o cancelamento

## 3. Teto de ritmo e recuperação

- [ ] 3.1 Implementar contador de duas ocorrências consecutivas sem resposta e ler o parâmetro pelo `ConfiguracaoPort`; verificar com testes unitários de 0, 1, 2 ausências, parâmetro válido e configuração ausente
- [ ] 3.2 Implementar reconciliação idempotente por horário devido: até 2 h envia uma vez, acima de 2 h expira; verificar com testes de tabela nas bordas de 2 h, duplicidade e pausa ativa
- [ ] 3.3 Aplicar espaçamento configurado pelo `ConfiguracaoPort` a lembretes recuperados e impedir rajada por pessoa/ocorrência; verificar com teste de worker usando relógio controlado, duas ocorrências vencidas e configuração ausente

## 4. Segurança de crise e validação

- [ ] 4.1 Garantir prioridade da crise, pausa e ausência de IA no disparo/recuperação; verificar com teste de integração em que a guarda dispara e nenhum lembrete ou chamada de IA ocorre
- [ ] 4.2 Validar os cenários da spec no worker e no fluxo local com fake de canal; verificar com `uv run pytest` nos testes unitários e de integração do lembrete, sem número real
