# Spec Delta

## Purpose

Especifica os limites e a recuperação dos lembretes da base, sem duplicar o motor, a fila ou a pontuação.

## ADDED Requirements

### Requirement: Limite de três toques por ocorrência
O sistema SHALL enviar no máximo três lembretes por ocorrência no dia local. A resposta “Fiz” MUST concluir a ocorrência e cancelar todos os toques ainda pendentes. Reprocessar uma mensagem ou job MUST NOT criar um toque ou conclusão duplicados.

#### Scenario: Conclusão cancela os próximos toques
- **WHEN** a pessoa responde “Fiz” antes do segundo toque
- **THEN** a ocorrência é concluída e nenhum toque restante é enviado

#### Scenario: Teto de envios
- **WHEN** uma ocorrência ainda não foi concluída e seus três toques já foram enviados
- **THEN** o sistema não agenda nem envia um quarto toque

### Requirement: Respostas de lembrete fechadas
O sistema SHALL oferecer “Fiz”, “Adiar 15 min” e “Hoje não” como opções interpretadas por código. MUST aceitar resposta numerada 1/2/3 como reserva. MUST NOT usar IA para interpretar essas opções. “Adiar 15 min” SHALL deslocar o próximo toque elegível sem exceder o teto; “Hoje não” SHALL encerrar os toques da ocorrência no dia local.

#### Scenario: Adiar uma ocorrência
- **WHEN** a pessoa seleciona “Adiar 15 min”
- **THEN** o próximo toque elegível é agendado para 15 minutos depois, respeitando o máximo de três envios

#### Scenario: Resposta numerada de reserva
- **WHEN** a enquete não está disponível e a pessoa responde “1”
- **THEN** o sistema trata a resposta como “Fiz” para a pergunta aberta correspondente, sem chamar IA

#### Scenario: Hoje não encerra o dia
- **WHEN** a pessoa seleciona “Hoje não”
- **THEN** não há novo toque dessa ocorrência no mesmo dia local e a resposta não recebe linguagem de culpa

### Requirement: Redução de ritmo após ausências
Depois de duas ocorrências consecutivas sem resposta, o sistema SHALL reduzir o ritmo de lembretes futuros conforme parâmetro configurável e válido do gerenciamento do sistema. MUST registrar a condição sem inferir estado de saúde ou motivação. A redução MUST NOT aumentar a frequência.

#### Scenario: Duas ausências consecutivas
- **WHEN** duas ocorrências consecutivas terminam sem resposta
- **THEN** a política aprovada de redução passa a valer para os lembretes seguintes

#### Scenario: Parâmetro ausente ou inválido
- **WHEN** não há parâmetro válido configurado para a redução
- **THEN** a política não é ativada com um valor inventado e o bloqueio fica visível para operação

### Requirement: Recuperação de atrasos sem rajada
Ao recuperar a fila após indisponibilidade, o sistema SHALL enviar lembretes vencidos há no máximo 2 h, quando ainda elegíveis, e MUST NOT enviar lembretes vencidos há mais de 2 h. A recuperação MUST ser idempotente e MUST NOT liberar vários toques pendentes da mesma ocorrência em sequência. O sistema MUST aplicar o limite entre mensagens recuperadas configurado no gerenciamento do sistema; se ausente ou inválido, MUST NOT disparar a recuperação em rajada.

#### Scenario: Atraso dentro da janela
- **WHEN** o worker retorna e um lembrete elegível venceu há 90 minutos
- **THEN** o lembrete é recuperado uma única vez, sem enviar toques subsequentes vencidos da mesma ocorrência em rajada

#### Scenario: Atraso além da janela
- **WHEN** o worker retorna e um lembrete venceu há mais de 2 h
- **THEN** o lembrete é marcado como expirado e não é enviado

#### Scenario: Reexecução da recuperação
- **WHEN** a tarefa de reconciliação é executada novamente para o mesmo lembrete recuperado
- **THEN** nenhum envio duplicado é realizado

### Requirement: Crise e pausa bloqueiam lembretes
O sistema SHALL aplicar o protocolo fixo de crise antes do fluxo de lembretes, sem IA, e pausar os lembretes quando houver sinal de crise. MUST enviar os números CVV 188 e SAMU 192 e alertar uma pessoa responsável. Com a pausa ativa, MUST NOT enviar lembretes até a retomada prevista pelo protocolo.

#### Scenario: Sinal de crise com lembrete agendado
- **WHEN** a guarda de crise detecta uma mensagem antes do disparo de um lembrete
- **THEN** envia a resposta fixa com CVV 188 e SAMU 192, alerta uma pessoa responsável e suprime o lembrete, sem chamar IA
