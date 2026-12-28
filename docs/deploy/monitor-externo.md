# Vigia externo: saber quando o bot cai

Repo público: nenhuma URL, token, host ou IP aqui. Quem executa é o dono.

São duas peças, porque nenhuma enxerga tudo sozinha:

| Peça | Onde roda | Avisa quando | Precisa de porta aberta |
|---|---|---|---|
| Healthchecks.io, check `worker` | fora de casa; o worker envia o ping | worker parado, servidor, luz ou internet fora, fila travada, banco fora | não |
| Healthchecks.io, check `whatsapp` | idem | sessão do WhatsApp diferente de `open` em 2 leituras, ou silêncio | não |
| Healthchecks.io, check `lembretes-e-fila` | idem | job (inclusive lembrete) vencido há mais de 5 min, em execução há mais de 10 min ou com falha na última hora, ou silêncio | não |
| Healthchecks.io, check `ia` | idem | menos de 20% do limite da chave do OpenRouter, chave sem limite, ou silêncio | não |
| `scripts/external_monitor.py` | outra máquina | API, nginx ou proxy não respondem em `/health` | só o `/health` público |

Os dois canais alertam uma vez na queda e uma vez na volta.

## O que o vigia não enxerga

- Se a mensagem chegou no celular. Sessão que diz `open` mas não entrega passa em branco: o teste com o telefone de teste continua.
- Lembrete descartado pela própria regra de atraso: o job termina com sucesso e não conta como atrasado.
- `/health` não testa o banco. Banco fora aparece pelo silêncio do `worker`, não pelo script.
- Outras rotas públicas, portal, disco e memória.
- O próprio script: se a máquina dele desligar, a queda só da API passa sem aviso. Se ela estiver na mesma casa do servidor, sem internet ela não envia; quem cobre é o Healthchecks.io.

## 1. Healthchecks.io (worker e WhatsApp)

1. Criar a conta (plano grátis). Em *Integrations*, adicionar **Telegram** (é o bot do próprio serviço) e manter o e-mail.
2. Criar os checks `worker`, `whatsapp`, `lembretes-e-fila` e `ia`: *Period* 1 minuto, *Grace* 4 minutos (alerta após 5 min sem ping).
3. No Coolify, gravar como segredo `HEARTBEAT_URL` (URL do check `worker`) e `MONITOR_WHATSAPP_URL` (URL do `whatsapp`), `MONITOR_LEMBRETES_URL` (URL do `lembretes-e-fila`) e `MONITOR_IA_URL` (URL do `ia`; exige `OPENROUTER_API_KEY`). Sem `/fail` no fim: o worker acrescenta.
4. Fazer o redeploy e conferir que os quatro checks ficam verdes em até 2 minutos.

## 2. Bot do Telegram (para o script)

1. No Telegram, falar com `@BotFather`, enviar `/newbot` e guardar o token.
2. Abrir a conversa com o bot novo e enviar qualquer mensagem.
3. No seu computador, descobrir o chat (o `read` evita o token no histórico); é o número em `chat.id`:

```sh
read -rsp 'token: ' TOKEN; echo
curl -s "https://api.telegram.org/bot$TOKEN/getUpdates"; unset TOKEN
```

## 3. Instalar o script

Onde: qualquer Linux com systemd e `python3` que fique ligado e **não** seja o servidor de produção (de preferência, fora da mesma rede). Sem dependências. Se só houver o próprio servidor, instalar no sistema dele, fora dos contêineres: pega a queda da API, e a do servidor fica com o Healthchecks.io.

Antes: o `/health` precisa responder de fora (`location = /health` no nginx, seção 5 do [guia de deploy](checklist-coolify.md)).

Na máquina do vigia, dentro de um clone do repositório:

```sh
sudo install -D -m 644 scripts/external_monitor.py /usr/local/lib/tehia-monitor/external_monitor.py
sudo install -m 644 scripts/systemd/tehia-monitor.service scripts/systemd/tehia-monitor.timer /etc/systemd/system/
sudo install -m 600 /dev/null /etc/tehia-monitor.env
sudo nano /etc/tehia-monitor.env
```

Conteúdo do arquivo (nunca vai para o git):

```sh
MONITOR_TARGET_URL=https://<dominio-publico>/health
TELEGRAM_BOT_TOKEN=<token do BotFather>
TELEGRAM_CHAT_ID=<chat.id>
```

Opcional: `MONITOR_FAILURE_THRESHOLD` (padrão 3 falhas seguidas, cerca de 3 minutos).

Testar o envio e ligar:

```sh
sudo sh -c 'set -a; . /etc/tehia-monitor.env; python3 /usr/local/lib/tehia-monitor/external_monitor.py --test'
sudo systemctl daemon-reload
sudo systemctl enable --now tehia-monitor.timer
journalctl -u tehia-monitor.service -n 20
```

## 4. Testar uma queda

Fazer em horário sem uso: os passos 2 e 3 param o bot de verdade.

1. **API (sem derrubar nada):** no arquivo do vigia, trocar o caminho de `MONITOR_TARGET_URL` por `/nao-existe`. Esperado: alerta em cerca de 3 minutos, um só. Desfazer: aviso de que voltou.
2. **Worker:** parar o contêiner `worker` no Coolify. Esperado: alerta do `worker` (e do `whatsapp`, que também silencia) em até 6 minutos. Religar: aviso de volta.
3. **WhatsApp:** parar o contêiner `evolution`. Esperado: alerta do `whatsapp` em cerca de 2 minutos. Religar e conferir que a sessão voltou sem pedir QR.

## Quando o alerta chegar

| Alerta | Olhar primeiro |
|---|---|
| `worker` | Coolify: contêiner `worker` e o banco; o servidor responde? |
| `whatsapp` | contêiner `evolution`; estado da instância ([guia](checklist-coolify.md), seção 2.6) |
| `lembretes-e-fila` | log do `worker` e tabela `procrastinate_jobs` (jobs `failed`, `doing` ou `todo` antigos) |
| `ia` | limite e saldo da chave no painel do OpenRouter |
| API não responde | contêiner `api`, proxy do Coolify e nginx |
