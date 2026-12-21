# Proposta

## Por quê

O `HEARTBEAT_URL` é lido em `settings.py`, mas nenhuma tarefa o chama. Sem heartbeat, o monitor externo não vê o worker parado: é o item 4 do plano B em `docs/deploy_homeserver_coolify.md`.

## O que muda

- Tarefa periódica do worker (a cada minuto) que faz `GET` em `HEARTBEAT_URL`.
- Sem `HEARTBEAT_URL` definido, a tarefa não faz nada e não registra erro.
- Falha de rede no ping vira log de aviso, sem derrubar o worker.

## Fora do escopo

- Escolha e configuração do monitor externo (card `deploy-monitor-externo`).
- Alertas por Telegram ou e-mail.
