## ADDED Requirements

### Requirement: Pontos do dia no jogo único
No jogo único, `ver_progresso` e `registrar_conclusao` SHALL devolver os pontos do dia em `points_today`, com meta e maior número de dias seguidos nulos. A mensagem SHALL citar "Pontos de hoje" somente quando houver pontos e não for a comemoração de um marco.

#### Scenario: Conclusão de tarefa com pontos
- **WHEN** a pessoa conclui pelo Muse uma tarefa que vale 3 pontos
- **THEN** a resposta traz `points_today` igual a 3 e a frase "Pontos de hoje: 3."

#### Scenario: Dia sem pontos
- **WHEN** a pessoa consulta o progresso sem ter pontos no dia
- **THEN** `points_today` é 0 e a mensagem não cita pontos
