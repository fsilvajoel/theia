# Deploy da Tehia no homeserver com Coolify

_Decisão do Joel: hospedar no servidor de casa, gerenciado pelo Coolify, em vez de contratar um VPS. Vale para a fase não oficial (MVP e Desafio). Legenda: [I] inferência, [verificar] confirmar._

**Estado:** é a próxima onda (`openspec/changes/deploy-coolify-go-live`). O Coolify está sendo configurado pelo Joel; nada está no ar. O `docker-compose.yml` já foi validado localmente (`docker compose config -q`).

## 1. Como fica

```
Internet ── Cloudflare Tunnel (só saída, sem abrir porta) ── landing / inscrição
                                                         └─ painel de controle (Cloudflare Access + MFA) [pós-MVP, fora da base]
Homeserver (Coolify)
 ├─ api        FastAPI: webhook interno, comandos, captura (e a API do painel, depois do MVP)
 ├─ worker     Procrastinate: agenda, reexecuta e cancela lembretes (ADR 0010)
 ├─ painel     Next.js (ADR 0014): fica para depois do MVP, fora da base
 ├─ evolution  Evolution API (sessão do WhatsApp em volume persistente)
 └─ redis      exigido pela Evolution

Externos: PostgreSQL no Supabase (ADR 0009, domínio + fila), OpenRouter (ADR 0011),
          Groq (ADR 0012), Grafana (ADR 0013)
```

**Ponto importante:** o WhatsApp não precisa de webhook público. A Evolution abre conexão de saída com o WhatsApp e chama a API pela rede interna do Docker (`http://api:8000/webhook/evolution`). Então **nada do WhatsApp fica exposto na internet**. O túnel só serve para a landing de inscrição (e, depois do MVP, o painel de controle). O banco, o LLM e a transcrição são conexões de saída para os provedores externos.

## 2. Coolify
1. No Coolify, criar um projeto `tehia` e um recurso **Docker Compose** a partir do GitHub `fsilvajoel/theia` (branch `main`, arquivo `docker-compose.yml` na raiz).
2. Variáveis de ambiente no Coolify (nunca no repositório): `DATABASE_URL` do Supabase (conexão direta ou pooler em modo sessão, ADR 0009), `AUTHENTICATION_API_KEY`, `EVOLUTION_DB_PASSWORD` (só letras e números), `WEBHOOK_APIKEY`, `CHAVE_MESTRA`, e as chaves do LLM e da transcrição (OpenRouter e Groq), tudo por variável de ambiente até o painel existir. Configuração e flags (`BATERIA_ATIVA`, `ENQUETE_ATIVA` etc.) ficam em variável de ambiente (o adaptador por tabela existe no código, mas não está ligado). A lista das chaves do dia 1 está em `docs/project/project-status.md`. O Compose ainda não repassa `ESPACAMENTO_ENVIOS_SEGUNDOS` (vale o padrão de 2 s). Quando o painel entrar (pós-MVP, ADR 0014), as chaves migram para o banco cifradas, e a chave de cifragem e o segredo de sessão do painel passam a ser variáveis também.
3. Volumes nomeados para `evolution_instances` e `evolution_db` (banco próprio da Evolution, no Compose). **A sessão do WhatsApp mora nele:** se esse volume se perder, é preciso parear o QR de novo. O Postgres do app não tem volume aqui, pois está no Supabase. O serviço `evolution-webhook` cria a instância e configura o webhook a cada deploy (termina com código 0).
4. Healthchecks nos serviços: `/health` na API; o worker não tem `/health` HTTP e usa `procrastinate healthchecks` mais o heartbeat externo (item 4 da seção 5; **o envio do heartbeat ainda não existe no código**: `HEARTBEAT_URL` é lida, mas nenhuma tarefa a chama) e restart `unless-stopped`.
5. Deploy automático a cada push na `main` (webhook do GitHub no Coolify).
6. Não publicar portas da Evolution nem do Redis.

## 3. Exposição (Cloudflare Tunnel)
- `cloudflared` como serviço no Coolify (ou o túnel nativo que o Coolify oferece [verificar versão]).
- `tehia.com.br` (ou subdomínio) → landing e formulário de inscrição.
- `admin.tehia.com.br` → painel de controle (depois do MVP), protegido por **Cloudflare Access** (login por e-mail só do Joel) e, dentro do painel, por MFA (ADR 0014).
- Sem port forwarding no roteador. IP de casa nunca aparece.

## 4. Backup

> Adiado por decisão do Joel: não é requisito do go-live nesta fase. A tabela abaixo é a proposta para quando voltar à pauta.

| O quê | Como | Frequência | Retenção |
|---|---|---|---|
| Postgres (Supabase) | Backup do próprio Supabase [verificar o que o plano inclui] e `pg_dump` agendado para bucket S3 compatível (Cloudflare R2 ou Backblaze B2), criptografado | a cada 6 h | 14 dias |
| Sessão da Evolution | `tar` do volume `evolution_instances` para o mesmo bucket | diário | 7 dias |
| Configuração | `docker-compose.yml` no Git; variáveis exportadas do Coolify em cofre de senhas | a cada mudança | — |

Custo: R2 e B2 têm faixa grátis que cobre esse volume [verificar]. **Testar a restauração uma vez antes do go-live**, restaurando o `pg_dump` num banco de teste.

## 5. Plano B: falta de luz ou de internet
O lembrete é o produto: se o servidor cai às 19h, ninguém recebe o lembrete das 19h. Camadas, da mais barata para a mais robusta:

1. **Nobreak** para servidor e roteador (30–60 min de autonomia) [I: ~R$500–900].
2. **Internet reserva:** roteador com failover para 4G ou o celular reserva em modo hotspot. Como tudo é conexão de saída, a troca de IP não quebra nada.
3. **Recuperação de atrasos no worker** (tarefas do Procrastinate com o horário também gravado nas tabelas do domínio, ADR 0010): ao voltar, lembretes atrasados até 2 h saem com "foi mal, atrasei: ..."; mais que 2 h, não envia e joga para o próximo check-in. Nada de rajada de mensagens velhas (também protege o número de bloqueio).
4. **Monitor externo:** Healthchecks.io ou UptimeRobot recebendo o heartbeat do worker (tarefa periódica) a cada minuto; sem ping por 3 min → alerta no celular do Joel (Telegram ou e-mail) [verificar plano grátis].
5. **Servidor reserva frio:** um VPS barato cadastrado no mesmo Coolify como segundo servidor, com o compose pronto e parado. Se a queda passar de ~1 h: subir no VPS, apontar para o mesmo Supabase (o banco não cai com o homeserver) e restaurar o último backup da sessão da Evolution. Meta: voltar em até 1 h. Custo só se usar, ou ~R$30–50/mês se ficar ligado [I].
6. **Contingência manual:** o celular da Tehia continua com o WhatsApp. Numa queda longa, o Joel avisa os usuários pelo próprio celular ("a Tehia está em manutenção, volto às X").

Recomendação para o MVP, alinhada às ondas (`docs/etapa8_implementacaoMVP.md`): 1, 3, 4 e 6 já na base (go-live); 2 até o beta da W2; 5 (VPS reserva frio) antes de abrir as inscrições, dentro da W3.

## 6. Segurança e LGPD
- Nesta fase não há dado de saúde, mas há dado pessoal (nome, telefone, tarefas). Disco do servidor criptografado, backups criptografados, acesso ao Coolify só pela rede local ou VPN (Tailscale).
- Servidor numa rede separada da rede da casa, se o roteador permitir (VLAN ou rede de convidados).
- Atualizações automáticas de segurança do sistema; senha forte e 2FA no Coolify.
- Logs estruturados sem conteúdo das mensagens nem dado pessoal; só IDs e tipos de evento. Seguem para o Grafana (ADR 0013).
- Há transferência internacional de dados: texto pseudonimizado para o OpenRouter, com `zdr` e sem coleta (ADR 0011), e áudio em memória para o Groq, com Zero Data Retention (ADR 0012). Isso precisa constar no aviso de privacidade.
- Até o painel existir (pós-MVP), as chaves de API ficam em variável de ambiente no Coolify; depois, cifradas no banco. Em ambos os casos nunca aparecem inteiras e nunca vão para log (ADR 0014).
