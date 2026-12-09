# Modelo do pedido ao Nemotron

Copie para `.nemotron/<nome-curto>.md` (ex.: `.nemotron/testes-toques.md`) e preencha. O Nemotron não viu a conversa: tudo o que ele precisa saber tem que estar aqui. Frases curtas, sem ambiguidade, nada de "como combinamos".

```markdown
# Pedido: <título curto>

## Objetivo
<1–2 frases: o que deve existir no fim.>

## Contexto mínimo
<Só as regras do projeto que afetam ESTA tarefa, copiadas do CLAUDE.md, da ADR ou da spec.
Ex.: "Responder 'Fiz' cancela os próximos toques do lembrete. Máximo de 3 toques.">

## Leia antes
- <caminho/arquivo> — <por que ler>

## Pode criar ou alterar (só estes)
- <caminho/arquivo>

## Não toque
- Qualquer arquivo fora da lista acima.
- .env, docs/custos_MVP_WhatsApp.xlsx, docs/projetoTDH.md, docs/pesquisa/.

## Regras
- pt-BR em textos, nomes de teste e mensagens.
- Python com tipagem em tudo; nada de Any.
- Não faça commit nem push. Não instale nada fora do ambiente do projeto.
- <Se for ADR: siga .claude/skills/nova-adr/SKILL.md, exceto o commit.>
- <Se for spec do OpenSpec: siga o formato de openspec/config.yaml e das specs existentes.>

## Critérios de pronto
- [ ] <item verificável 1>
- [ ] <item verificável 2>

## Como validar
<Comando exato, ex.: `uv run pytest tests/unit/test_toques.py -q`. Rode e só termine com tudo passando.>

## Resposta final
1. Arquivos criados/alterados (um por linha).
2. Os critérios de pronto, cada um marcado ✅ ou ❌, com uma linha de explicação.
3. Saída resumida do comando de validação.
```

## Rodada 2 (correção)

Use o mesmo arquivo, renomeado com o sufixo `-r2` (ex.: `.nemotron/testes-toques-r2.md`), e troque "Objetivo" e "Critérios de pronto" por:

```markdown
## Objetivo
Corrigir só os itens ❌ abaixo, sem desfazer o que já está certo.

## Já está certo (não mexa)
- ✅ <item>

## Falta corrigir
- ❌ <item> — <o que está errado, com arquivo:linha e o comportamento esperado>
```
