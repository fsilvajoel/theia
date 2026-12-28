# Administração: API por token e área no portal

A IA (OpenRouter) tenta uma **cadeia ordenada** de modelos. A cadeia fica na tabela
`configuracao_operacional` (chave `ia.cadeia_modelos`, JSON com a lista de IDs) e muda sem
redeploy: API e worker leem com cache de 45 s por processo. Só IDs de modelo vão ao banco;
`OPENROUTER_API_KEY` continua só em variável de ambiente.

**Cadeia padrão do código** (vale se a chave não existir, estiver inválida ou o banco cair
sem cache): `deepseek/deepseek-v4.1-flash` → `openai/gpt-6-luna` → `z-ai/glm-5.3:free`.

## Quando avança para o próximo modelo

402, 404, 429, 5xx, timeout e erro de transporte. **Não** avançam: 401/403 (chave inválida)
e resposta inválida (JSON quebrado).

> A OpenRouter é chamada com ZDR forçado. Um modelo **sem endpoint ZDR devolve 404** e é pulado
> (visível em "último erro" do estado). Um ID digitado sem ZDR é, na prática, inútil.

## Ligar a API

Defina `ADMIN_API_TOKEN` (segredo longo e aleatório, no Coolify; rotacione trocando a variável).
**Sem a variável, as rotas `/admin/*` nem existem (404).** Os arquivos Compose não listam essa
variável: em produção ela só chega à `api` porque o Coolify injeta as variáveis do recurso em todos
os serviços (conferir depois de cadastrar). O nginx não publica `/admin/`: chame pela rede interna. Nunca registre o token em log, issue ou chat.

Autenticação: `Authorization: Bearer <token>`. Sem cabeçalho → 401; token errado → 403.

| Rota | O que faz |
|---|---|
| `GET /admin/ia/cadeia` | cadeia efetiva, `origem` (`banco`/`padrao`), `atualizado_em` |
| `PUT /admin/ia/cadeia` | corpo `{"modelos": ["provedor/modelo", ...]}`: 1 a 5 IDs, sem repetição; 422 se inválido; `avisos` se o ID não consta na lista pública |
| `GET /admin/ia/estado` | por modelo: último sucesso e último código de erro, com horário |

Exemplo (o token vem de variável de ambiente, nunca digitado em histórico compartilhado):

```bash
curl -s -H "Authorization: Bearer $ADMIN_API_TOKEN" http://api:8000/admin/ia/cadeia
curl -s -X PUT -H "Authorization: Bearer $ADMIN_API_TOKEN" -H "Content-Type: application/json" \
  -d '{"modelos":["deepseek/deepseek-v4.1-flash","openai/gpt-6-luna"]}' http://api:8000/admin/ia/cadeia
```

## Migração

`0023_roteamento_ia` cria `configuracao_operacional` e `ia_estado_modelo`. O serviço `migrar` a
aplica sozinho a cada deploy.

## Área administrativa no portal (`/admin`)

Tela e API (`/api/admin/*`) para trocar sem deploy:

| O que | Chave no banco | Limites | Sem valor no banco |
|---|---|---|---|
| Cadeia de modelos de IA | `ia.cadeia_modelos` | 1 a 5 IDs | cadeia padrão do código |
| Ritmo do "digitando…" | `whatsapp.ritmo_resposta` | 0 a 30 s | `ATRASO_DIGITACAO_MIN/MAX_SEGUNDOS` |
| Extrações por IA por pessoa e dia | `captura.ia_limite_diario` | 0 a 500 | `CAPTURA_IA_LIMITE_DIARIO` |
| Intervalo reduzido dos lembretes (min) | `lembrete.intervalo_reduzido_minutos` | 31 a 1440 | `LEMBRETE_INTERVALO_REDUZIDO_MINUTOS` |
| Espaçamento de lembretes atrasados (min) | `lembrete.espacamento_recuperacao_minutos` | 1 a 120 | `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS` |

Mostra também o estado dos modelos (só códigos e horários) e as 30 últimas alterações. Mudanças
valem no worker em até 45 s. O ritmo vale para **todos** os envios do worker, inclusive os
agendados. Zerar ou baixar muito aumenta o risco de bloqueio do número.

### Variáveis a criar no Coolify (recurso da aplicação)

| Variável | Valor |
|---|---|
| `ADMIN_WEB_EMAILS` | e-mail(s) da(s) conta(s) do portal que administram, separados por vírgula |
| `ADMIN_TOTP_SECRET` | segredo base32 (abaixo), marcado como segredo |

Exigem `WEB_ATIVA=true` e o perfil `portal`. Sem as duas, ou com segredo ilegível ou com menos
de 16 bytes (log `admin.configuracao_invalida`), telas e rotas respondem 404. Depois de cadastrar,
faça o redeploy.

Gerar o segredo (no seu computador, não em log nem chat):

```bash
python3 -c "import base64,secrets;print(base64.b32encode(secrets.token_bytes(20)).decode())"
```

No aplicativo autenticador, adicione uma conta por "chave de configuração": o mesmo texto,
baseada em tempo (6 dígitos, 30 s, SHA-1). Guarde o segredo em um cofre.

### Como entrar

1. Entre no portal com uma conta listada (cadastro completo).
2. Abra `https://<seu-dominio>/admin` digitando o endereço (não há link no menu).
3. Informe o código do autenticador. O acesso dura 15 minutos, sem renovação.

Quem não é administrador, ou não entrou, recebe 404.

### Segurança

- A lista é conferida no servidor a cada pedido; o cookie administrativo (`HttpOnly`, `Secure`,
  `SameSite=Strict`) é preso à sessão do portal. Sair da conta o invalida.
- "Encerrar o acesso administrativo" apaga o cookie do aparelho; uma cópia dele, junto da sessão,
  valeria até vencer. Trocar `ADMIN_TOTP_SECRET` (ou `WEB_SEGREDO`) revoga na hora.
- Cinco códigos errados em 15 minutos, ou 20 em 24 h, bloqueiam novas tentativas. Cada código
  vale uma vez. Quem tiver a senha da conta pode provocar o bloqueio de propósito.
- **Risco da entrada provisória** (`LOGIN_FIXO_*`): se a conta administradora entra por senha
  fixa, a senha é o primeiro fator. Ela sozinha não administra (falta o TOTP), mas dá acesso à
  conta. Use senha longa e única e prefira o link por e-mail quando houver SMTP.
- O segredo TOTP fica em variável de ambiente: quem lê o ambiente do servidor lê o segredo.
- Escrita só da própria origem e em JSON (mesma guarda de `/api`).

### Auditoria

Tabela `admin_auditoria` (migração `0034_admin_audit`): quem, chave, valor anterior e novo, quando,
e as tentativas do segundo fator. Vale também para a API por token (autor `token_api`). Alteração
feita direto por SQL não é registrada. Guarda o e-mail do administrador.

### Ritmo pela API por token

`GET` e `PUT /admin/whatsapp/ritmo` (`{"min_ms": 3000, "max_ms": 6000}`), com o mesmo
`ADMIN_API_TOKEN` e os mesmos 401/403/404 das rotas de IA.
