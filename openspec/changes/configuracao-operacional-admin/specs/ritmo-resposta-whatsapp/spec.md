## ADDED Requirements

### Requirement: Ritmo de resposta do WhatsApp editável
O ritmo de resposta SHALL ser lido da chave `whatsapp.ritmo_resposta` da tabela `configuracao_operacional`, com valor JSON `{"min_ms": int, "max_ms": int}` e o mesmo cache por processo (30 a 60 s) da cadeia de modelos. A mudança MUST valer no worker sem reinício, em até o TTL. O padrão do código SHALL ser `min_ms=3000`, `max_ms=6000` (comportamento atual). Valor ausente, JSON quebrado ou fora da validação SHALL cair no padrão com log de aviso `ritmo_invalido`, sem o valor.

#### Scenario: Edição refletida sem reiniciar
- **GIVEN** o worker rodando com o ritmo `{3000, 6000}` em cache
- **WHEN** o administrador grava `{1000, 2000}` e passa o TTL
- **THEN** a resposta seguinte usa atraso sorteado entre 1000 e 2000 ms, sem reinício

#### Scenario: Valor inválido volta ao padrão
- **GIVEN** o banco com `min_ms` maior que `max_ms`, valor negativo, acima de 30000 ou JSON quebrado
- **WHEN** o ritmo é lido
- **THEN** vale `{3000, 6000}` e um aviso `ritmo_invalido` é logado, sem o valor

#### Scenario: Banco indisponível
- **WHEN** a leitura do ritmo falha
- **THEN** vale o último valor em cache; sem cache, o padrão

### Requirement: Atraso aplicado às respostas de conversa
Cada resposta de conversa SHALL receber atraso sorteado entre `min_ms` e `max_ms`, repassado como `delay` ao `sendText` da Evolution API v2 (que mostra "digitando…" e só então entrega). A Evolution MUST executar a espera; o worker MUST NOT usar `sleep` nem manter transação de banco aberta durante o envio. O timeout HTTP SHALL somar o atraso ao limite base.

#### Scenario: Atraso dentro da faixa
- **GIVEN** o ritmo `{2000, 4000}`
- **WHEN** o worker envia uma resposta de conversa
- **THEN** o corpo do `sendText` leva `delay` entre 2000 e 4000 e o timeout é o base mais o `delay`

#### Scenario: Ritmo zerado
- **GIVEN** o ritmo `{0, 0}`
- **WHEN** o worker envia uma resposta
- **THEN** o corpo não leva `delay` ou leva `delay = 0`

#### Scenario: Atraso não segura o banco
- **WHEN** a resposta é enviada com atraso de 6 s
- **THEN** nenhuma transação ou sessão de banco permanece aberta durante a chamada de envio

### Requirement: Envios agendados não sofrem o atraso de conversa
Lembretes, check-ins, cards e demais envios iniciados pelo sistema (não por mensagem recebida) MUST NOT receber o atraso de `whatsapp.ritmo_resposta`. Continuam sujeitos apenas ao espaçamento entre envios já existente (`ESPACAMENTO_ENVIOS_SEGUNDOS`), que protege contra rajadas.

#### Scenario: Check-in sem atraso de conversa
- **GIVEN** o ritmo `{3000, 6000}`
- **WHEN** o check-in diário é enviado
- **THEN** o corpo do `sendText` não leva o `delay` do ritmo de resposta

### Requirement: API administrativa do ritmo
O FastAPI SHALL expor `GET /admin/whatsapp/ritmo` e `PUT /admin/whatsapp/ritmo`, com a mesma autenticação da API da cadeia (`Authorization: Bearer`, `ADMIN_API_TOKEN`, comparação em tempo constante, 404 se o token não estiver definido). O `PUT` SHALL aceitar `{"min_ms": int, "max_ms": int}` com `0 <= min_ms <= max_ms <= 30000`; fora disso, 422 e nada é gravado. O `GET` SHALL devolver o ritmo efetivo, a origem (`banco` ou `padrao`) e `atualizado_em`.

#### Scenario: Gravação válida
- **WHEN** o administrador envia `{"min_ms": 3000, "max_ms": 6000}`
- **THEN** o ritmo é gravado e a resposta traz o valor efetivo

#### Scenario: Faixa inválida
- **WHEN** o corpo tem `min_ms` maior que `max_ms`, valor negativo, acima de 30000 ou não inteiro
- **THEN** a resposta é 422 e o ritmo anterior permanece

#### Scenario: Sem autenticação
- **WHEN** a requisição chega sem token ou com token errado
- **THEN** a resposta é 401 ou 403 e nada é lido nem gravado

### Requirement: Latência real observável
O envio da resposta SHALL registrar no log estruturado do lote `obs-logs` o campo `latencia_ms` (do recebimento do webhook até a conclusão do envio) e o `atraso_ms` aplicado. Um dashboard Grafana versionado SHALL comparar a latência real (Loki) com a faixa alvo configurada, sem segredos no JSON.

#### Scenario: Log com latência e atraso
- **WHEN** uma resposta é enviada
- **THEN** o log traz `latencia_ms` e `atraso_ms`, sem texto de usuário, número de telefone ou chave

#### Scenario: Dashboard importável
- **WHEN** o JSON do dashboard é importado no Grafana com a fonte de dados Loki
- **THEN** os painéis de p50/p95 de `latencia_ms` e da faixa alvo carregam sem editar o JSON à mão
