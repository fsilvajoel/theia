# Tasks

## 1. Compose e configuração segura

- [ ] 1.1 Conferir o mapeamento do Compose para `AUTHENTICATION_API_KEY`, removendo dependência do nome antigo sem divulgar valores; verificar com teste/inspeção de configuração renderizada e busca por nomes antigos nos arquivos ativos
- [ ] 1.2 Validar portas e redes dos serviços Evolution/Redis e o deploy Coolify apontado à `main`; verificar com `docker compose config -q` e checklist de rede sem credenciais
- [ ] 1.3 Verificar exclusão de `.env` e ausência de segredos no diff/artefatos; verificar com `git check-ignore .env`, revisão de diff e varredura segura de nomes/chaves de teste, nunca valores reais

## 2. Backup e recuperação

- [ ] 2.1 Configurar/confirmar backup do Postgres com intervalo máximo de 6 h, criptografia e retenção aprovada; verificar com teste de configuração do agendador e timestamps de duas execuções sem expor dados
- [ ] 2.2 Restaurar uma cópia em banco isolado e documentar o resultado sem conteúdo; verificar com consulta técnica de integridade e evidência operacional sanitizada

## 3. Go-live, beta e congelamento

- [ ] 3.1 Montar checklist de go-live para 17/12 com healthcheck, smoke sintético, monitor, contingência e autorização; verificar com execução dos testes de health/API/worker e registro dos gates pendentes
- [ ] 3.2 Registrar beta de 17–20/12 e congelamento de 20/12, separando mudanças do dia 1 e itens posteriores atrás de flag; verificar com teste de configuração de flags/defaults e revisão do escopo de release
- [ ] 3.3 Confirmar no ambiente de teste que a versão da Evolution aceita o nome `AUTHENTICATION_API_KEY`; verificar com teste de autenticação sem imprimir ou registrar o valor do segredo
