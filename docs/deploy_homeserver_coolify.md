# Tehia no homeserver com Coolify: visão geral e contingência

_Decisão do Joel: hospedar no servidor de casa, gerenciado pelo Coolify, em vez de contratar um VPS. Vale para a fase não oficial (MVP e Desafio). Legenda: [I] inferência, [verificar] confirmar._

**Situação:** produção no ar. O passo a passo, as variáveis, o nginx e o rollback estão no [guia de deploy](deploy/checklist-coolify.md).

## 1. Como fica

```
GitHub (push na main) ── verificar ── imagens no GHCR ── webhook ── Coolify baixa e sobe
Internet ── nginx (TLS, só as rotas liberadas) ── proxy do Coolify
Homeserver (Coolify, docker-compose.prod.yml)
 ├─ api        FastAPI: webhook interno, comandos, captura
 ├─ worker     Procrastinate: agenda, reexecuta e cancela lembretes (ADR 0010)
 ├─ portal     Next.js: só com COMPOSE_PROFILES=portal (não publicado)
 ├─ migrar     migrações a cada deploy
 ├─ evolution  Evolution API (sessão do WhatsApp em volume persistente)
 └─ evolution-db, redis   exigidos pela Evolution

Externos: PostgreSQL no Supabase (ADR 0009, domínio + fila), OpenRouter (ADR 0011), Groq (ADR 0012)
```

O WhatsApp não precisa de webhook público: a Evolution abre conexão de saída e chama a API pela rede interna do Docker. O banco, o LLM e a transcrição também são conexões de saída.

## 2. Coolify

Recurso Docker Compose com `docker-compose.prod.yml`, imagens prontas do GHCR e *Auto Deploy* desligado. Ver [guia de deploy](deploy/checklist-coolify.md), seções 1 e 2. **A sessão do WhatsApp mora nos volumes da Evolution:** se forem perdidos, é preciso parear o QR de novo.

## 3. Exposição

Só o nginx com o domínio do projeto é público, e só nas rotas listadas no [guia de deploy](deploy/checklist-coolify.md), seção 5. Painel de controle (ADR 0014) fica para depois do MVP.

## 4. Backup

> Adiado por decisão do Joel: não é requisito nesta fase. A tabela abaixo é a proposta para quando voltar à pauta.

| O quê | Como | Frequência | Retenção |
|---|---|---|---|
| Postgres (Supabase) | Backup do próprio Supabase [verificar o que o plano inclui] e `pg_dump` agendado para bucket S3 compatível, criptografado | a cada 6 h | 14 dias |
| Sessão da Evolution | `tar` do volume `evolution_instances` para o mesmo bucket | diário | 7 dias |
| Configuração | Compose no Git; variáveis exportadas do Coolify em cofre de senhas | a cada mudança | — |

Testar a restauração num banco de teste antes de confiar no backup.

## 5. Plano B: falta de luz ou de internet

O lembrete é o produto: se o servidor cai às 19h, ninguém recebe o lembrete das 19h. Camadas, da mais barata para a mais robusta:

1. **Nobreak** para servidor e roteador (30–60 min de autonomia) [I: ~R$500–900].
2. **Internet reserva:** roteador com failover para 4G ou celular em modo hotspot. Como tudo é conexão de saída, a troca de IP não quebra nada.
3. **Recuperação de atrasos no worker** (no código): ao voltar, o que atrasou pouco é enviado com espaçamento; o que passou de 2 h não sai. Para lembretes, exige `LEMBRETE_ESPACAMENTO_RECUPERACAO_MINUTOS`.
4. **Monitor externo** (ainda não implementado): ver [plano de monitoramento](deploy/plano-monitoramento-logs.md).
5. **Servidor reserva frio:** um VPS no mesmo Coolify, parado. Se a queda passar de ~1 h, subir nele com o mesmo Supabase e a sessão da Evolution restaurada do backup. Meta: voltar em até 1 h [I: custo só se usar].
6. **Contingência manual:** o celular da Tehia continua com o WhatsApp; numa queda longa, o Joel avisa os usuários pelo próprio celular.

Recomendação: 1, 3, 4 e 6 na base; 2 no beta; 5 antes de abrir inscrições.

## 6. Segurança e LGPD

- Há dado pessoal (nome, telefone, e-mail, tarefas). Disco do servidor e backups criptografados; acesso ao Coolify só pela rede local ou VPN.
- Servidor numa rede separada da rede da casa, se o roteador permitir.
- Atualizações automáticas de segurança; senha forte e 2FA no Coolify.
- Logs em JSON sem conteúdo de mensagem nem dado pessoal (ADR 0021). Ainda não vão para o Grafana (ADR 0013).
- Transferência internacional: texto pseudonimizado para o OpenRouter, com `zdr` e sem coleta (ADR 0011), e áudio em memória para o Groq. Precisa constar no aviso de privacidade.
- Chaves de API ficam em variável de ambiente no Coolify e nunca vão para log.
