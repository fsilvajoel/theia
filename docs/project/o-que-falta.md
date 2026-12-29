# O que falta nas specs

Levantamento do que continua aberto em `openspec/changes/*/tasks.md`, conferido contra o código. Um item só sai de aberto com arquivo ou teste que o comprove. Fora deste levantamento: `privacidade-antes-do-beta`, `logs-json-seguros`, `turmas-*`, `espacamento-envios-centralizado` e `revisao-lista-crise`.

## Só código

Dá para fazer sem depender de ninguém.

- **integracao-fluxos-principais-pg5433** (1–8): não há alvo `make integracao` nem `tests/integracao/conftest.py`. As 3 falhas atuais não foram investigadas.
- **limpeza-datas-remanescentes** (1–6): várias migrações ainda têm `Create Date`. O levantamento não foi registrado no design.
- **deploy-pipeline-producao** (2.1, 2.2, 2.3, 2.6, 3.1–3.4): faltam `uv` fixado na imagem, a correção de `opensspec/` no `.dockerignore` e `cap_drop`/`no-new-privileges`. Os caminhos `infra/deploy/` e `ci.yml` mudaram; ver "Obsoleto".
- **configuracao-operacional-admin** (6.2–6.4, 6.6, 7.1–7.3): a leitura do ritmo (`ler_ritmo`) e a rota `admin_whatsapp` existem; falta levar o ritmo ao cliente da Evolution, o teste de integração, o log de latência, o painel e o runbook.
- **gerenciamento-configuracoes-operacionais** (1.1–2.4, 3.4, 3.5): a área administrativa com TOTP e auditoria existe; faltam as chaves de ritmo, bateria e revisão, e a troca com rollback.
- **clarificacao-conversacional-limitada** (1.2–4.1): nada implementado.
- **governanca-prompts-guardrails-ia** (1.2–4.3): falta a camada de prompt-base, validação de saída e conjunto sintético. O inventário do repositório de referência precisa de acesso a ele.
- **desafio-ano-novo-2027** (3.5, 4.1, 9.1–9.4): não há `planos` nem `pode()`. A migração de `pontos_eventos`, `dias` e `sequencias` já existe (`0007_pontuacao`), mas falta aplicar e reverter em banco de teste.
- **bateria-sugestao-atividades** (3–6, exceto o que depende do dono): falta teste de bateria não informada, de captura de log, de resíduo no encerramento e o `make verificar`.
- **conector-muse-gamificacao** (8.1 a 8.3): falta guardar o id da tarefa na pergunta de lembrete (8.1), não gravar evento de uso após `APAGAR` (8.2) e fazer só a primeira conclusão simultânea responder "feito", com as demais "já estava marcada" (8.3).
- **Scripts de teste** (#81): `scripts/checar_cobertura.py` imprime 0,0% em todas as camadas, e `pytest -n` falha na coleta por causa dos ids aleatórios.
- **Itens de ensaio local** (deploy-coolify-go-live 1.3–1.5, deploy-migracao-supabase 1–4, deploy-smoke-teste-ambiente 2, deploy-runbook-operacao 4, deploy-doc-coolify-atualizar 1–5): podem ser feitos no dev, sem produção.

## Precisa do dono

Decisão, conta, credencial, produção ou teste com serviço real.

- **Decisões:** texto da sugestão de bateria (bateria-sugestao-atividades 1); valor fictício de telefone de teste (telefone-teste-neutro 1); limite e efeito da clarificação (clarificacao-conversacional-limitada 1.1); landing do go-live (deploy-landing-decisao); serviço de monitor externo (deploy-monitor-externo 1.1); aprovação de merge e proteção da `main` (deploy-pipeline-producao 4.2).
- **Muse / OAuth:** registro do conector, redirect, teste de autorização em navegador sem login, tarefa agendada, decisão sobre registro dinâmico (conector-muse-gamificacao 6.1, 6.2, 7.1–7.6). O 7.2 (token pessoal) só se o OAuth falhar, e hoje o Muse não conseguiu ler os metadados OAuth do servidor. Criar, listar, remover, remarcar e desfazer tarefas pelo Muse (`muse-tarefas`, PR #66; PR #77) faltam o teste real; quem já conectou precisa conectar de novo e aceitar o texto atualizado. Confirmar também se o Cloudflare barra o conector (não confirmado).
- **Dependências do OAuth do Muse:** os avisos de Starlette e FastAPI alcançam o OAuth; a atualização pede PR próprio (ver project-status.md, "Dependências com aviso").
- **Aceite no WhatsApp** (PR #78): teste real com o link do termo. Apagar na recusa e expirar cadastro abandonado dependem de decisão.
- **Deploy sem queda** (PR #76): aprovar ou ajustar a [proposta](../deploy/queda-no-deploy.md) (healthcheck mais cedo e pular deploy repetido). Nada foi aplicado.
- **WhatsApp e Muse reais, celular e jurídico:** bora-junto-canais 1.6, 1.7, 2.3, 2.4, 3.6, 4.2, 4.3, 5.1, 5.2; bora-junto-mvp 2.6; bora-junto-retrospectiva-cobranca 2.2, 4.5, 4.6, 5.1–5.4 (Pix real e devolução só com ok).
- **Coolify, Supabase, chaves e produção:** deploy-coolify-go-live 1.6–1.8, 2.3, 2.4, 3.1–3.5; deploy-migracao-supabase 5–9 (inclui aceite e `pg_dump`); deploy-pipeline-producao 5.1, 5.2; deploy-monitor-externo 1.2–1.5, 2.1–2.5; deploy-smoke-teste-ambiente 3, 4; deploy-runbook-operacao 2, 3; deploy-compose-validacao-ci 5.
- **Teste real:** desafio-ano-novo-2027 2.1 (enquete real), 10.1 (ensaio beta), 10.2 (métrica sobre o ensaio); monitor-checagens-operacionais 1.8 (Evolution), 2.1, 2.2.

## Obsoleto

- **onboarding-meta-diaria** (1–7): a meta diária já existe em `pontuacao/fluxos/meta.py` com outro comportamento. Em "pular" ela não grava a meta padrão, como testa `test_palavra_pular_encerra_sem_gravar`. O texto `onboarding.pedir_meta` também não existe. Revisar a spec antes de implementar.
- **deploy-pipeline-producao** (2.4, 2.5, 3.2): o desenho de produção mudou. Hoje são `docker-compose.prod.yml` na raiz, `verificar.yml` e `deploy.yml`, sem `infra/deploy/` nem `ci.yml`. O próprio arquivo de tarefas registra isso. Reescrever essas tarefas no desenho atual antes de arquivar.
