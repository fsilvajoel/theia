# Proposal

## Why

A Tehia é o motor; o Muse (agente pessoal da Meta) pode ser mais um canal. Um conector customizado, sem revisão da Meta, valida rápido se ver e registrar o progresso dentro do Muse faz a pessoa voltar. O foco é a gamificação, porque lembrar o Muse já faz. Base: `docs/project/etapa0-muse.md` e `docs/project/prd-conector-muse.md`. Onde o PRD diverge (foco em tarefas e lembretes, espera por resposta da Meta), valem as decisões do dono registradas aqui.

## What Changes

- Conector remoto MCP (Streamable HTTP) na API existente, desligado por padrão pela flag `MUSE_ATIVO`.
- Quatro ferramentas, sem campo de texto livre: `ver_progresso`, `proxima_acao`, `registrar_conclusao` e `ver_guilda`.
- Vínculo entre a conta do Muse e o telefone: OAuth com código de uso único pedido no WhatsApp da Tehia (comando `MUSE`), com consentimento explícito.
- Revogação pelo comando `MUSE SAIR`; o `APAGAR` remove o vínculo.
- Configuração só por variável de ambiente (URL base e credenciais), pronta para a API publicada.
- Entrega em duas partes: (A) tudo que não depende da API publicada, testável localmente; (B) o que depende da publicação.

Fora do escopo:

- Lembretes, criação, edição ou adiamento de tarefas pelo Muse.
- Bateria do dia como ferramenta e sugestão pela bateria.
- Ranking com apelidos de outras pessoas, criar ou entrar em guilda, códigos e links de guilda.
- Publicar no diretório de conectores, revisão da Meta, contato ou cadastro na Meta.
- Diagnóstico, remédio, humor ou qualquer dado de saúde.
- API REST pública de gamificação e outros canais.
- Cobrança.

## Capabilities

### New Capabilities

- `vinculo-conta-muse`: como a conta do Muse é ligada a um telefone da Tehia, autenticada, revogada e apagada.
- `conector-muse`: exposição do conector, flag, ferramentas de gamificação, privacidade e limites.

### Modified Capabilities

Nenhuma (`openspec/specs/` ainda está vazio).

## Impact

- Código previsto: `src/tehia/apps/api/muse/` (entrada), `src/tehia/modulos/muse/` (vínculo), consultas novas em `pontuacao` e `captura/tarefa`, comandos `MUSE` e `MUSE SAIR`, apagador, uma migração.
- Configuração: `.env.example` e `docker-compose.yml` (variáveis `MUSE_*`).
- Dependência nova: SDK oficial `mcp` para Python (compatibilidade a confirmar).
- Infraestrutura (parte B): rotas do conector liberadas no nginx.
- Privacidade: texto das tarefas e progresso passam a ir para a Meta quando a pessoa usa o conector; o termo de uso precisa dizer isso.
