# API administrativa: cadeia de modelos de IA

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
**Sem a variável, as rotas `/admin/*` nem existem (404).** Mantenha a API na rede interna ou atrás
do Cloudflare Access. Nunca registre o token em log, issue ou chat.

Autenticação: `Authorization: Bearer <token>`. Sem cabeçalho → 401; token errado → 403.

| Rota | O que faz |
|---|---|
| `GET /admin/ia/cadeia` | cadeia efetiva, `origem` (`banco`/`padrao`), `atualizado_em` |
| `PUT /admin/ia/cadeia` | corpo `{"modelos": ["provedor/modelo", ...]}`: 1 a 5 IDs, sem repetição; 422 se inválido; `avisos` se o ID não consta na lista pública |
| `GET /admin/ia/estado` | por modelo: último sucesso e último código de erro, com horário |

Exemplo (o token vem de variável de ambiente, nunca digitado em histórico compartilhado):

```bash
curl -s -H "Authorization: Bearer $ADMIN_API_TOKEN" https://HOST/admin/ia/cadeia
curl -s -X PUT -H "Authorization: Bearer $ADMIN_API_TOKEN" -H "Content-Type: application/json" \
  -d '{"modelos":["deepseek/deepseek-v4.1-flash","openai/gpt-6-luna"]}' https://HOST/admin/ia/cadeia
```

## Migração

`0023_roteamento_ia` cria `configuracao_operacional` e `ia_estado_modelo`. Aplicar com
`alembic upgrade heads` antes do deploy do código.
