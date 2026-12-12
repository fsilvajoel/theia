# Setup de skills do projeto

Este guia registra como reutilizar as skills do repositório em outros ambientes de agentes.

## Local canônico

- As skills do projeto ficam em `.agents/skills/<nome>/SKILL.md`.
- Cada diretório de skill mantém seus próprios recursos, como `references/`; ao copiar skills, preserve a árvore toda, não apenas `SKILL.md`.
- `.claude/skills/` mantém a compatibilidade com Claude Code. Neste repositório, as skills OpenSpec apontam por symlink para `.agents/skills/`; `nova-adr` é uma cópia e deve permanecer sincronizada.
- Para agentes configurados para ler skills de projeto, use `.agents/skills/` como diretório de descoberta. Não é necessário instalar dependências para carregar os arquivos.

## Inventário importado

Estas são as oito skills existentes em `.claude/skills/`; todas têm diretório correspondente em `.agents/skills/`.

| Skill | Uso |
|---|---|
| `nova-adr` | Registrar decisões de arquitetura, stack ou ferramenta no padrão ADR do projeto. |
| `openspec` | Direcionar perguntas e trabalhos OpenSpec para o fluxo adequado. |
| `openspec-apply-change` | Implementar tarefas de uma mudança OpenSpec. |
| `openspec-archive-change` | Arquivar uma mudança concluída. |
| `openspec-explore` | Explorar uma ideia ou problema sem implementar. |
| `openspec-propose` | Criar proposta, specs, design e tarefas de uma mudança. |
| `openspec-sync-specs` | Sincronizar specs delta com as specs principais. |
| `openspec-update-change` | Revisar artefatos existentes sem alterar código. |

O inventário inclui diretórios de skill reais; nomes citados no conteúdo de uma skill, mas sem diretório e `SKILL.md` próprios, não são skills instaladas.

## Reutilizar em outro ambiente

1. Ao clonar ou copiar este repositório, preserve `.agents/skills/` e todos os arquivos abaixo dele.
2. Configure o agente/ambiente para descobrir skills em `.agents/skills/`. Se o ambiente usar outro diretório canônico, copie os diretórios completos para esse local e mantenha `.agents/skills/` como fonte deste projeto.
3. Para Claude Code, preserve também `.claude/skills/`. Em ambientes sem suporte a symlinks, copie os diretórios e mantenha os arquivos sincronizados com `.agents/skills/`.
4. Confirme que cada `SKILL.md` tem frontmatter YAML iniciado por `---`, com `name` igual ao nome do diretório e `description` que explique quando ativar a skill.
5. Se o agente não descobrir skills automaticamente, configure a integração do ambiente para carregá-las; este guia, por si só, não altera a configuração do runtime.

## Adicionar ou atualizar uma skill

1. Crie `.agents/skills/<nome-kebab-case>/SKILL.md`.
2. Inclua frontmatter com `name` e `description`, seguido por instruções concisas, acionáveis e específicas do projeto.
3. Coloque material de apoio dentro da pasta da skill e referencie-o por caminhos relativos.
4. Se a skill também precisar estar disponível no Claude Code, adicione `.claude/skills/<nome-kebab-case>` apontando para `.agents/skills/<nome-kebab-case>`. Evite manter duas versões independentes.
5. Atualize o inventário deste documento e verifique a correspondência dos nomes e arquivos entre os diretórios.

## Verificação rápida

Execute na raiz do repositório para conferir os metadados e a correspondência com Claude:

```bash
python - <<'PY'
from pathlib import Path

project = Path(".agents/skills")
claude = Path(".claude/skills")

for skill in sorted(path for path in project.iterdir() if path.is_dir()):
    document = skill / "SKILL.md"
    if not document.is_file():
        raise SystemExit(f"SKILL.md ausente: {document}")
    content = document.read_text(encoding="utf-8")
    if not content.startswith("---\n"):
        raise SystemExit(f"Frontmatter ausente: {document}")
    frontmatter = content.split("---", 2)[1].splitlines()
    fields = dict(line.split(":", 1) for line in frontmatter if ":" in line)
    if fields.get("name", "").strip() != skill.name or not fields.get("description"):
        raise SystemExit(f"Metadados inválidos: {document}")

for skill in sorted(claude.iterdir()):
    source = skill.resolve() / "SKILL.md"
    target = project / skill.name / "SKILL.md"
    if not source.is_file() or not target.is_file():
        raise SystemExit(f"Skill sem par: {skill.name}")
    if source.read_bytes() != target.read_bytes():
        raise SystemExit(f"Skill divergente: {skill.name}")

print("Skills do projeto e cópias Claude verificadas.")
PY
```

## Limites de execução

Skills são instruções de projeto, não autorização para ações externas. Regras de maior prioridade, segurança, escopo pedido pelo usuário e políticas do ambiente prevalecem. Em particular, uma instrução de skill para executar comandos, alterar dados ou criar commits não autoriza por si só essa ação.

Metadados como `allowed-tools` podem depender do runtime de origem; confirme o suporte no ambiente de destino e configure permissões nele. Esses metadados não substituem controles de acesso reais.
