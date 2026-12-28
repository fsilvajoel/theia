# Publicar o Bora junto (conta web, desafios, sessões e ligação do WhatsApp)

Repo público: nada de IP, host, URL de painel ou segredo aqui. Base: [checklist do Coolify](checklist-coolify.md).

## Antes de publicar (obrigatório)

- [ ] **Revisão jurídica do termo** (página `/termo` do portal).
- [ ] **Ok do Joel** para publicar.
- [ ] **`WEB_CABECALHO_IP` definido e testado** (seção 4). Sem ele não há limite por IP.

## 1. Como fica

| Serviço | Exposição |
|---|---|
| `portal` (porta 3000) | domínio próprio; é a única entrada da web |
| `api` (porta 8000) | rede interna; no domínio dela, só as rotas que já eram públicas (`/health`, `/g/`, `/muse/`) |
| `worker`, banco, Evolution, Redis | rede interna |

O navegador chama `/api/*` no próprio portal, que repassa para `http://api:8000`. Esse destino é **fixado no build** da imagem (`API_INTERNA`): definir a variável no Coolify não muda nada.

### Imagem `theia-portal`

O workflow `deploy` publica `ghcr.io/fsilvajoel/theia-portal` junto da `theia-api`, e já aciona o Coolify no mesmo disparo. No Compose de produção o `portal` fica num perfil **desligado**: o merge na `main` não o baixa nem o sobe, e a API segue como está.

Para ligar:

1. Pacote novo no GHCR nasce **privado**: deixar o servidor com `docker login ghcr.io` (token `read:packages`) ou mudar a visibilidade para *Public*.
2. Cadastrar `COMPOSE_PROFILES=portal` no Coolify e refazer o deploy.
3. Conferir que o contêiner `portal` subiu. Ainda não testado no Coolify: se ele ignorar a variável, tirar a linha `profiles` do Compose por PR.

## 2. Domínio

- [ ] DNS e certificado de `<dominio-portal>`.
- [ ] No Coolify, domínio do serviço `portal`: `http://<dominio-portal>:3000`.
- [ ] `WEB_URL_BASE=https://<dominio-portal>`: sem caminho e igual ao endereço do navegador (a API recusa escrita de outra origem; o link do e-mail usa esse valor).
- [ ] No nginx, um `server` para o portal:

```nginx
server {
    listen 443 ssl;
    server_name <dominio-portal>;
    ssl_certificate     <caminho-do-certificado>;
    ssl_certificate_key <caminho-da-chave>;
    access_log off;    # o link do convite leva o token no caminho

    location / {
        proxy_pass http://<proxy-do-coolify>;
        include proxy_params;
        proxy_set_header X-Tehia-IP $remote_addr;    # seção 4: sobrescreve o do cliente
    }
}
```

## 3. E-mail (SMTP)

A entrada é só por link no e-mail: sem SMTP ninguém entra.

- [ ] Contratar um provedor de e-mail transacional e verificar o domínio do remetente.
- [ ] Publicar no DNS o **SPF** e o **DKIM** que o provedor indicar (DMARC recomendado).
- [ ] `SMTP_HOST`, `SMTP_PORTA` (587), `SMTP_USUARIO`, `SMTP_SENHA`, `EMAIL_REMETENTE`. A conexão usa **STARTTLS** (`SMTP_TLS=true`); a porta 465 (TLS implícito) não funciona.
- [ ] Desligar no provedor o rastreamento de cliques: ele reescreve o link de entrada.

## 4. IP real (obrigatório)

O repasse do portal **não envia** `X-Forwarded-For` e **repassa intacto** um valor forjado. Por isso a API só acredita no cabeçalho nomeado em `WEB_CABECALHO_IP`.

- O proxy da frente precisa **sobrescrever** esse cabeçalho com o IP que ele vê, **nunca repassar o do cliente**.
- O portal não pode ser alcançável por fora desse proxy (nenhuma porta publicada; o proxy do Coolify e o servidor não respondem direto à internet). Quem chega por fora escreve o IP que quiser.
- Vazio = **sem limite por IP**: sobram o teto global (200 envios de link a cada 15 minutos), que um único abusador esgota para todos, e o de 5 envios por hora por e-mail. Com ele, cada IP tem 10.
- Nunca usar `X-Forwarded-For`.

| Borda | `WEB_CABECALHO_IP` | O que garantir |
|---|---|---|
| Cloudflare | `CF-Connecting-IP` | a origem só aceita tráfego da Cloudflare (túnel ou firewall); no nginx, não sobrescrever com `$remote_addr` |
| nginx como primeira camada | `X-Tehia-IP` | o `proxy_set_header` da seção 2 |

- [ ] Teste de fora, depois de ligar (não envia e-mail; o endereço é inválido de propósito). Trocar `<cabecalho>` pelo nome configurado:

```sh
for i in $(seq 1 11); do
  curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<dominio-portal>/api/entrar \
    -H 'Origin: https://<dominio-portal>' -H 'Content-Type: application/json' \
    -H "<cabecalho>: 203.0.113.$i" -d '{"email":"x"}'
done
```

Esperado: dez `422` e um `429`. Onze `422` = o valor do cliente está passando: **desligar a web** (seção 9, passo 1) e corrigir a borda.

## 5. Logs e o token do convite

O convite é `https://<dominio-portal>/convite/<token>`, e quem tem o link entra no grupo. O token aparece no caminho, no `Referer` e, no login, em `?next=`.

| Ponto | Situação |
|---|---|
| API (uvicorn) | grava log de acesso, mas só recebe o token no corpo do pedido |
| Portal (Next) | não grava log de acesso; registra só falhas do repasse, com o caminho de `/api` |
| nginx | `access_log off` no `server` do portal (seção 2) |
| Proxy do Coolify, Cloudflare ou outra camada | conferir que o log de acesso está desligado ou não guarda caminho nem `Referer` |

Vazou um link: o dono do desafio troca o link na tela.

## 6. Variáveis e flags

Tudo desligado por padrão. Cadastrar uma vez no Coolify; o Compose repassa a `api` e `worker`. Não criar variável vazia.

| Nome | Valor |
|---|---|
| `WEB_ATIVA` | `true` para ligar conta e API web |
| `DESAFIOS_ATIVOS` | `true` para ligar os desafios; exige `WEB_ATIVA`. Liga também o comando DESAFIO no WhatsApp e as ferramentas de desafio do Muse (só para quem aceitar o texto novo) |
| `SALAS_ATIVAS` | `true` para ligar as sessões de 25 minutos e o aviso por e-mail; exige `DESAFIOS_ATIVOS` |
| `LIGAR_WHATSAPP_ATIVO` | `true` para ligar o número à conta da web e juntar contas; exige `WEB_ATIVA` |
| `WEB_URL_BASE` | `https://<dominio-portal>` |
| `WEB_CABECALHO_IP` | seção 4 |
| `WEB_SEGREDO` | gerado pelo Coolify (`SERVICE_PASSWORD_64_WEB`); não cadastrar. Trocar invalida os links de convite e de entrada já enviados e as sessões |
| `SMTP_*`, `EMAIL_REMETENTE` | seção 3 |

Com `WEB_ATIVA=true` e faltando URL, segredo, `SMTP_HOST` ou `EMAIL_REMETENTE`, `api` e `worker` não sobem. O mesmo vale para uma flag ligada sem a que ela exige: **o bot do WhatsApp cai junto**. Por isso, ligue uma por vez nesta ordem e desligue sempre na ordem contrária. `GUILDAS_ATIVAS` continua `false`.

Ordem: deploy com tudo desligado → `COMPOSE_PROFILES=portal` → `WEB_ATIVA=true` → testar a entrada por e-mail e a seção 4 → `DESAFIOS_ATIVOS=true` → `SALAS_ATIVAS=true` → `LIGAR_WHATSAPP_ATIVO=true`.

Antes de `LIGAR_WHATSAPP_ATIVO`: juntar duas contas **não tem volta**. Testar primeiro com dois cadastros seus. `NUMERO_TEHIA` preenche o botão que abre o WhatsApp; sem ele, a tela mostra só o código.

## 7. Liberar por Pix

O primeiro desafio de cada pessoa é grátis (4 vagas). Do segundo em diante, ele aguarda liberação e a tela mostra o valor e um código.

1. Conferir o Pix recebido e o código informado.
2. No *Terminal* do contêiner `api`:

```sh
python -m tehia.apps.worker.desafios_admin liberar <código>
```

Saída: `Desafio liberado: 10 vagas, início AAAA-MM-DD.` Se o início escolhido já passou, começa no dia da liberação. Repetir não muda nada. Código errado: `Código não encontrado.` e saída 1.

## 8. Resumo do teste

```sh
python -m tehia.apps.worker.desafios_admin resumo
```

Só contagens, sem apelido, e-mail ou id:

| Linha | O que conta |
|---|---|
| Grupos | desafios existentes |
| Pessoas | quem participa de algum |
| Voltaram no 3º dia | com dia ativo no dia da entrada + 2; quem ainda não completou esse dia fica fora do total |
| Convites aceitos por desafio | participantes além de quem criou, do maior para o menor |
| Segundos desafios liberados | desafios do segundo em diante já liberados |

É o retrato do banco agora: quem saiu ou apagou a conta não entra.

## 9. Volta atrás

1. Desligar tudo de uma vez, no mesmo *Redeploy*: `LIGAR_WHATSAPP_ATIVO`, `SALAS_ATIVAS`, `DESAFIOS_ATIVOS` e `WEB_ATIVA` em `false`. Deixar uma das três primeiras ligada com `WEB_ATIVA=false` impede `api` e `worker` de subir. As rotas `/api` somem; os dados ficam.
   - Só as sessões: `SALAS_ATIVAS=false`.
   - Só a ligação: `LIGAR_WHATSAPP_ATIVO=false`. Quem já ligou continua ligado, mas não consegue desligar o número pela tela enquanto a flag estiver desligada.
   - Só os desafios: `DESAFIOS_ATIVOS=false` **e** `SALAS_ATIVAS=false`.
2. Para tirar as telas, apagar `COMPOSE_PROFILES` e refazer o deploy; conferir que o contêiner `portal` parou.
3. Para voltar a um `IMAGE_TAG` anterior à imagem `theia-portal`, desligar antes o perfil: essa versão do portal não existe.
4. Migrações não são desfeitas pela volta de imagem, e uma imagem anterior não conhece as novas: o serviço `migrar` falha e a API não sobe. Para voltar a imagem, rode antes, com a imagem atual:
   - para a versão só com conta e desafios: `alembic downgrade 0026_desafios` (apaga sessões, presenças e avisos ligados);
   - para a versão anterior ao Bora junto: `alembic downgrade 0024_muse` (apaga também os desafios; é recusado se já houver conta criada na web).

   Contas já juntadas não se separam em nenhum dos casos. Com contas na web, prefira desligar as flags.
