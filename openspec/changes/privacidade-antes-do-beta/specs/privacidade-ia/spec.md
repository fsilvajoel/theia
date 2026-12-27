## ADDED Requirements

### Requirement: Restrições de privacidade em toda chamada ao provedor de IA
Toda chamada ao OpenRouter SHALL exigir `zdr: true`, `data_collection: "deny"` e `require_parameters: true`, no modelo principal e na reserva, e MUST NOT haver configuração ou fallback que as relaxe (ADR 0011).

#### Scenario: Chamada ao modelo principal
- **WHEN** o sistema pede extração ou classificação
- **THEN** o corpo da requisição contém as três restrições

#### Scenario: Chamada de reserva
- **WHEN** o modelo principal falha e a reserva é acionada
- **THEN** a requisição da reserva contém as mesmas três restrições

#### Scenario: Nenhum provedor compatível
- **WHEN** o principal responde que nenhum provedor atende às restrições
- **THEN** o sistema tenta a reserva com as mesmas restrições e, se também falhar, devolve erro sem relaxar nada

### Requirement: Texto pseudonimizado em todo envio
Todo texto da pessoa enviado ao provedor de IA SHALL passar antes pela pseudonimização de telefone e e-mail, inclusive na classificação de intenção.

#### Scenario: Classificação de intenção com telefone
- **WHEN** o roteamento por IA está ligado e a mensagem contém telefone ou e-mail
- **THEN** o texto enviado traz marcadores no lugar deles
