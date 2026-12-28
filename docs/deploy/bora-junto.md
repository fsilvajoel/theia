# Publicar o Bora junto (conta web, desafios, sessões e ligação do WhatsApp)

Repo público: nada de IP, host, URL de painel ou segredo aqui. Base: [guia de deploy](checklist-coolify.md).

**Situação:** o código está na `main` e em produção com todas as flags desligadas; o portal não está publicado.

## Antes de publicar (obrigatório)

- [ ] **Revisão jurídica do termo** (página `/termo` do portal).
- [ ] **Ok do Joel** para publicar.
- [ ] **`WEB_CABECALHO_IP` definido e testado** (seção 4). Sem ele não há limite por IP.
- [ ] **Cobrança e retrospectiva:** só ligar depois dos testes das seções 10 e 11.

## 1. Como fica

| Serviço | Exposição |
|---|---|
| `portal` (porta 3000) | domínio próprio; é a única entrada da web |
| `api` (porta 8000) | rede interna; no domínio dela, só as rotas que já eram públicas (`/health`, `/g/`, `/muse/`) e o aviso do pagamento (`/pagamentos/aviso/`, seção 11). Nada de `/api` nesse domínio |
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

A entrada das pessoas é por link no e-mail. Antes do SMTP, só a conta da entrada provisória (seção 3.1) consegue entrar.

- [ ] Contratar um provedor de e-mail transacional e verificar o domínio do remetente.
- [ ] Publicar no DNS o **SPF** e o **DKIM** que o provedor indicar (DMARC recomendado).
- [ ] `SMTP_HOST`, `SMTP_PORTA` (587), `SMTP_USUARIO`, `SMTP_SENHA`, `EMAIL_REMETENTE`. Com `SMTP_TLS=true`, a porta 587 usa STARTTLS e a 465 abre já em TLS.
- [ ] Desligar no provedor o rastreamento de cliques: ele reescreve o link de entrada.

### 3.1. Entrada provisória (uma conta, sem SMTP)

Serve para publicar o portal antes do provedor de e-mail. Cadastrar **só no Coolify** (o repositório é público: nada de valor real aqui):

- `LOGIN_FIXO_EMAIL`: o e-mail da conta (ex.: `dona@example.com`).
- `LOGIN_FIXO_SENHA`: a senha. Use uma longa e exclusiva.

Com as duas preenchidas, `WEB_ATIVA=true` dispensa `SMTP_HOST` e `EMAIL_REMETENTE`, e `/entrar` pede e-mail e senha. A conta nova passa pelo cadastro normal. Sem SMTP, nenhum e-mail é enviado (nem o aviso de sessão). Erros de senha: 5 por hora por e-mail, 10 a cada 15 minutos por IP (com `WEB_CABECALHO_IP`) e 200 no total; passou disso, 429.

**Desligar:** primeiro configure o SMTP **ou** ponha `WEB_ATIVA=false` (e as flags que dependem dela, seção 9). Só então apague `LOGIN_FIXO_EMAIL` e `LOGIN_FIXO_SENHA` e refaça o deploy. Apagar sem SMTP e com a web ligada impede `api` e `worker` de subir, e o bot cai junto.

As sessões abertas seguem valendo até expirar (30 dias). Para encerrar: em **Conta**, "Sair de todos os aparelhos"; ou no *Terminal* do banco, trocando o e-mail:

```sql
DELETE FROM sessoes_web WHERE usuario_id IN (
  SELECT usuario_id FROM acessos WHERE tipo = 'email' AND identificador = 'dona@example.com'
);
```

Trocar só a senha também não encerra sessões.

### 3.2. Contas de teste

`LOGIN_CONTAS_TESTE` (vazia por padrão) cria entradas extras por senha, no formato `email:senha` separadas por vírgula. Vale para elas o mesmo que para a entrada provisória: dispensam SMTP e têm o mesmo limite de tentativas. Passo a passo: [teste com várias pessoas](teste-com-varias-pessoas.md).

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
| `AVISOS_WEB_ATIVOS` | `true` para o horário na tarefa da web e os avisos dela no WhatsApp; exige `LIGAR_WHATSAPP_ATIVO` |
| `RETROSPECTIVA_ATIVA` | `true` para ligar o cartão de retrospectiva (seção 10); exige `DESAFIOS_ATIVOS` |
| `RETROSPECTIVA_SITE` | opcional; texto do rodapé do cartão, sem caminho (ex.: `<dominio-portal>`) |
| `COBRANCA_ATIVA` | `true` para cobrar por Pix (seção 11); exige `DESAFIOS_ATIVOS` e as três `MERCADO_PAGO_*` |
| `JOGO_UNICO_ATIVO` | `true` para um jogo só: dias ativos, sequência com coringa e resgate, peso e pontos do dia (só para a própria pessoa), sem meta diária, guildas nem cards dos dias 7 e 21. Com `FECHAMENTO_ATIVO=true` sai também o resumo do fim do dia (ligado por padrão; `SEM RESUMO` desliga). Desligar volta ao comportamento anterior |
| `META_DIARIA_ATIVA` | `true` para a pessoa poder escolher uma meta de pontos por dia (WhatsApp e aba Meu jogo); só vale com `JOGO_UNICO_ATIVO` e exige a migração `0039_meta_diaria` |
| `MERCADO_PAGO_TOKEN` | token do provedor (seção 11). Primeiro o de teste |
| `MERCADO_PAGO_SEGREDO_AVISO` | segredo que o provedor usa para assinar o aviso (seção 11) |
| `MERCADO_PAGO_URL_AVISO` | endereço público do aviso: `https://<dominio-api>/pagamentos/aviso/mercadopago` |
| `WEB_URL_BASE` | `https://<dominio-portal>` |
| `WEB_CABECALHO_IP` | seção 4 |
| `WEB_SEGREDO` | gerado pelo Coolify (`SERVICE_PASSWORD_64_WEB`); não cadastrar. Trocar invalida os links de convite e de entrada já enviados e as sessões |
| `SMTP_*`, `EMAIL_REMETENTE` | seção 3 |
| `LOGIN_FIXO_EMAIL`, `LOGIN_FIXO_SENHA` | opcional; entrada provisória de uma conta (seção 3.1) |
| `LOGIN_CONTAS_TESTE` | opcional; contas de teste por senha (seção 3.2) |

Com `WEB_ATIVA=true` e faltando URL, segredo, `SMTP_HOST` ou `EMAIL_REMETENTE` (os dois últimos dispensados pela seção 3.1), `api` e `worker` não sobem. O mesmo vale para uma flag ligada sem a que ela exige, e para `COBRANCA_ATIVA` sem as três `MERCADO_PAGO_*`: **o bot do WhatsApp cai junto**. Por isso, ligue uma por vez nesta ordem e desligue sempre na ordem contrária. `GUILDAS_ATIVAS` continua `false`.

Ordem: deploy com tudo desligado → `COMPOSE_PROFILES=portal` → `WEB_ATIVA=true` → testar a entrada por e-mail e a seção 4 → `DESAFIOS_ATIVOS=true` → `SALAS_ATIVAS=true` → `LIGAR_WHATSAPP_ATIVO=true` → `AVISOS_WEB_ATIVOS=true` (depois de testar a ligação) → `RETROSPECTIVA_ATIVA=true` (seção 10) → `COBRANCA_ATIVA=true` (seção 11, só depois dos testes).

Antes de `LIGAR_WHATSAPP_ATIVO`: juntar duas contas **não tem volta**. Testar primeiro com dois cadastros seus. `NUMERO_TEHIA` preenche o botão que abre o WhatsApp; sem ele, a tela mostra só o código.

## 7. Liberar por Pix

O primeiro desafio de cada pessoa é grátis (4 vagas). Do segundo em diante, ele aguarda liberação e a tela mostra o valor e um código. Com `COBRANCA_ATIVA=true`, o Pix sai na tela e a liberação é automática (seção 11); o comando abaixo segue como reserva.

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
   - Só os avisos da web: `AVISOS_WEB_ATIVOS=false`.
   - Só a ligação: `LIGAR_WHATSAPP_ATIVO=false` **e** `AVISOS_WEB_ATIVOS=false`. Quem já ligou continua ligado, mas não consegue desligar o número pela tela enquanto a flag estiver desligada.
   - Só os desafios: `DESAFIOS_ATIVOS=false` **e** `SALAS_ATIVAS=false`.
   - Só o cartão: `RETROSPECTIVA_ATIVA=false`. As rotas do cartão respondem 404 e a tela esconde a função.
   - Só a cobrança: `COBRANCA_ATIVA=false`. Para de criar Pix; o aviso e a conferência das cobranças abertas seguem enquanto a credencial estiver cadastrada. Desligar a flag não cancela cobrança aberta.
   - Ordem: `COBRANCA_ATIVA`, `RETROSPECTIVA_ATIVA`, depois as demais, sempre na ordem contrária da seção 6.
2. Para tirar as telas, apagar `COMPOSE_PROFILES` e refazer o deploy; conferir que o contêiner `portal` parou.
3. Para voltar a um `IMAGE_TAG` anterior à imagem `theia-portal`, desligar antes o perfil: essa versão do portal não existe.
4. Migrações não são desfeitas pela volta de imagem, e uma imagem anterior não conhece as novas: o serviço `migrar` falha e a API não sobe. Para voltar a imagem, rode antes, com a imagem atual:
   - para a versão só com conta e desafios: `alembic downgrade 0026_desafios` (apaga sessões, presenças e avisos ligados);
   - para a versão anterior ao Bora junto: `alembic downgrade 0024_muse` (apaga também os desafios; é recusado se já houver conta criada na web).

   Contas já juntadas não se separam em nenhum dos casos. Com contas na web, prefira desligar as flags.

## 10. Retrospectiva (cartão)

Ligar: `RETROSPECTIVA_ATIVA=true` (exige `DESAFIOS_ATIVOS`). Sem nenhuma outra variável.

Teste antes de ligar, no ambiente de teste:

- [ ] Um desafio de teste já encerrado, com duas contas. Antes do prazo (2 dias depois do último dia), a rota responde 409 `ainda_nao`.
- [ ] Depois do prazo: o cartão sai nos dois formatos, e a tela mostra a prévia, o botão de compartilhar e "Baixar imagem".
- [ ] Apelido de outra pessoa só aparece com autorização dela. O próprio apelido e os próprios dias vêm desligados.
- [ ] Desligar a autorização e conferir que o cartão novo não mostra mais o apelido.
- [ ] Conta de fora do desafio recebe 404.
- [ ] Limite de 20 cartões a cada 15 minutos por conta, com 429 no excedente.

Operação: não há comando. Falhas:

| Sintoma | O que olhar |
|---|---|
| 404 em todas as rotas do cartão | flag desligada, ou `DESAFIOS_ATIVOS` desligada |
| 500 "Tentar de novo" | erro ao desenhar. Ver a contagem de cartões no log. O evento não tem apelido nem id; o log de acesso tem o id do desafio no endereço, como em toda rota |
| 409 `ainda_nao` | normal antes do prazo |
| 429 | normal: limite por conta |

## 11. Cobrança por Pix

Passos do dono no painel do provedor (Mercado Pago). Conferir tudo antes de ligar:

1. Confirmar no painel se a conta de **pessoa física** aceita cobrança Pix por API e qual é a tarifa atual. Consulta de 28/12/2026: 0,99% para Pix. [CONFERIR NO PAINEL]
2. Pegar o **token de teste** e cadastrar em `MERCADO_PAGO_TOKEN`. Não usar o de produção antes do teste.
3. Criar a notificação (aviso) com o endereço `MERCADO_PAGO_URL_AVISO` e o evento de pagamento. [CONFERIR NO PAINEL: nome exato do evento]
4. Copiar o segredo de assinatura do aviso para `MERCADO_PAGO_SEGREDO_AVISO`. [CONFERIR NO PAINEL: onde o segredo aparece]
5. No proxy, publicar **só** o caminho `/pagamentos/aviso/mercadopago` do domínio da api. Nada de `/api` nesse domínio.

Teste de borda, sem pagamento (trocar `<dominio-api>`):

```sh
curl -s -o /dev/null -w '%{http_code}\n' -X POST https://<dominio-api>/pagamentos/aviso/mercadopago -d '{}'
```

Esperado: `401` (sem assinatura, sem efeito). Outro código: conferir o proxy e o segredo.

Teste de ponta a ponta, com o token de teste, antes de ligar:

- [ ] Criar uma cobrança com um documento de teste do provedor.
- [ ] Pagar o Pix pelo ambiente de teste do provedor, conforme o que ele permite. [CONFERIR NO PAINEL]
- [ ] O aviso chega com 200 e o desafio é liberado uma vez. Repetir o aviso não muda nada.
- [ ] "Já paguei" responde sem liberar duas vezes.
- [ ] Pix pago depois de a liberação ter sido feita à mão: vira `a_devolver`.

Depois do teste, trocar para o token de produção só com o ok do Joel, e fazer um Pix real de R$ 29,90 com a devolução dele, também com o ok do Joel.

Ligar: `COBRANCA_ATIVA=true`, por último (seção 6).

Operação:

No *Terminal* do contêiner `api`:

```sh
python -m tehia.apps.worker.desafios_admin pendencias
python -m tehia.apps.worker.desafios_admin estornar <código>
```

- `pendencias`: mostra as cobranças `divergente` e `a_devolver`, com código, valor e id no provedor, ou `Nenhuma cobrança pendente.`
- `estornar`: pede a devolução ao provedor. Aceita o código da cobrança (o de `pendencias`) ou o código de liberação do desafio. Só fica `estornada` quando o provedor confirma; se responder `o provedor ainda não confirmou`, repetir depois é seguro (não devolve duas vezes).
- Devolvido antes de alguém entrar: o desafio volta a aguardar liberação. Com convidados dentro, continua.
- Pagamento contestado ou devolvido em parte vira `divergente` e aparece em `pendencias`. O desafio continua como está, mesmo depois de `estornar`: decidir caso a caso.
- Log `cobranca.pagamento_extra`: chegou um segundo pagamento da mesma cobrança. Conferir e devolver pelo painel do provedor. Log `cobranca.recusada`: o provedor recusou criar o Pix; se repetir com documentos certos, conferir a conta e a chave Pix.
- `liberar <código>` (seção 7), com cobrança aberta, cancela a cobrança. Se ela já foi paga, vira `a_devolver`.

Situações de uma cobrança: `criada`, `paga`, `vencida`, `divergente` (valor ou moeda errados), `a_devolver`, `estornada`. Não há devolução automática.

Falhas:

| Sintoma | O que olhar |
|---|---|
| `api` ou `worker` não sobem | flag ligada sem a que ela exige, ou `MERCADO_PAGO_*` faltando (seção 6) |
| Bot do WhatsApp caiu | mesma causa. Desligar `COBRANCA_ATIVA` e depois a flag que faltou |
| 503 `pagamento_indisponivel` | token, rede ou provedor fora do ar. Não é erro de código |
| Aviso responde 401 | segredo diferente do painel, ou aviso de fora do caminho publicado |
| Aviso responde 500 de novo | consulta ao provedor falhando (token ou rede). O provedor reenvia |
| Pagou e o desafio não foi liberado | `pendencias`. A conferência roda a cada 15 minutos. "Já paguei" também consulta |
| Situação `divergente` ou `a_devolver` | conferir valor e pagador. Devolver com `estornar <código>` |
| Aparece CPF, e-mail ou corpo do aviso em log ou erro | desligar `COBRANCA_ATIVA` e avisar o Joel. É bug: não deveria ser gravado |
| 429 | normal: limite por conta |

## 12. Operação e volta: resumo

- Ligar: flags em ordem, com teste antes de cada uma (seções 6, 10 e 11).
- Desligar: flag de cobrança primeiro. Cobranças abertas não são canceladas sozinhas; o worker cuida delas enquanto a credencial existir.
- Migrações `0029` (cartão) e `0030` (cobrança) não são desfeitas pela volta de imagem, e uma imagem anterior a elas não as conhece: o `migrar` falha (seção 9, passo 4). O normal é desligar as flags e corrigir para a frente, sem voltar a imagem. Desfazer (`alembic downgrade 0028_whatsapp_link`) **apaga o registro de todos os pagamentos** e as autorizações de apelido: só com cópia do banco e o ok do Joel.
