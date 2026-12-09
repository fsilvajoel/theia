---
name: nemotron-worker
description: Delega trabalho braçal do Theia ao Nemotron (modelo grátis da NVIDIA via OpenRouter), com o Claude como chefe que recorta a tarefa, escreve um pedido claro, audita e faz o commit. Use sempre que for criar rascunhos de ADR, especificações (OpenSpec) ou regras de negócio em docs/; suítes de testes unitários ou de integração em tests/; componentes iniciais, esqueletos ou boilerplate repetitivo (rotas FastAPI, modelos, fixtures, adaptadores). Use mesmo que o pedido não cite o Nemotron, como "escreve os testes de X", "rascunha a ADR de Y", "monta o esqueleto do webhook" ou "documenta a regra Z". Não use para decidir estratégia ou produto, nem para arquivos que o Claude está editando no momento.
---

# Nemotron worker

O Nemotron é rápido, grátis e bom para volume, mas não viu a conversa e erra quando o pedido é vago. Você (Claude) é o tech lead: decide o quê e o porquê, escreve um pedido fechado, dispara, confere tudo e assina o commit. O valor está em poupar o seu limite sem perder qualidade. Por isso o pedido precisa ser **claro e objetivo**, e a auditoria não é opcional.

## Quando usar e quando não usar

Use para:
- rascunho de ADR (seguindo `nova-adr`), spec do OpenSpec ou documento de regra de negócio;
- suítes de teste unitário e de integração;
- boilerplate: esqueleto de módulo, rotas, modelos, fixtures, adaptadores.

Não use (faça você ou pergunte ao Joel):
- decisão de produto, de arquitetura ou de estratégia (o Nemotron rascunha, mas quem decide é o Joel);
- arquivo que você está editando agora (dois escritores no mesmo arquivo se atropelam);
- tarefa que exige ler `.env`, `docs/custos_MVP_WhatsApp.xlsx`, `docs/projetoTDH.md` ou `docs/pesquisa/`. Os modelos `:free` do OpenRouter podem guardar os prompts, então material estratégico não sai daqui.

## Fluxo

### 1. Recorte e escolha o modelo
Uma tarefa = um pedido = uma lista fechada de arquivos. Tarefas independentes podem ir em pedidos paralelos, desde que as listas de arquivos não se cruzem.

| Tarefa | Modelo (`delegar.sh … <modelo>`) |
|---|---|
| Quase tudo: boilerplate, docs, testes, specs, ADR | `super` (padrão) |
| Difícil: muitas regras cruzadas, integração com várias peças, lógica sutil | `ultra` |

### 2. Escreva o pedido
Copie o modelo de `references/modelo-pedido.md` para `.nemotron/<nome-curto>.md` e preencha. A pasta `.nemotron/` fica fora do git. O que faz um bom pedido:
- **Contexto mínimo copiado, não referenciado**: cole as 3–5 regras que importam (do `CLAUDE.md`, da ADR, da spec). "Siga as regras do projeto" não diz nada a ele.
- **Lista fechada de arquivos** que ele pode criar ou alterar.
- **Critérios de pronto verificáveis**, que você consegue checar com um comando ou com uma leitura rápida. "Testes bons" não serve; "cobre Fiz, Adiar 15 min e Hoje não, e o 3º toque sem resposta não agenda 4º" serve.
- **Comando de validação exato**, para ele rodar antes de terminar.

### 3. Dispare em segundo plano
Na raiz do repositório:

```bash
bash .claude/skills/nemotron-worker/scripts/delegar.sh .nemotron/<nome-curto>.md super
```

Rode com `run_in_background`. O script tem limite de 15 min, tenta de novo 1 vez em caso de falha e grava tudo em `.nemotron/<nome-curto>.log`. Enquanto isso, siga em **outros** arquivos. Não reescreva por conta própria o que foi delegado.

Se o script terminar com erro (código 1 = ambiente/chave, 2 = falhou nas 2 tentativas), diga isso com clareza e pare. Não finja o trabalho do Nemotron.

### 4. Audite com checklist
O Nemotron devolve um checklist autoavaliado, que não é prova. Confira você mesmo:
1. `git status` e `git diff`: ele mexeu só nos arquivos da lista? Se tocou em outro arquivo, reverta essa parte.
2. Rode o comando de validação.
3. Leia o resultado contra cada critério de pronto e monte o seu checklist ✅/❌, com uma linha de prova por item.
4. Confira as regras do produto que costumam escapar: nada de dado de saúde, nenhuma alegação de tratar TDAH, tom acolhedor e sem culpa, respostas numeradas 1/2/3.

### 5. Rodada 2, se precisar
Se houver ❌ que não seja trivial, mande uma segunda rodada usando a seção "Rodada 2" do modelo: liste o que já está ✅ (para ele não mexer) e só os ❌, cada um com arquivo:linha e o comportamento esperado. São **no máximo 2 rodadas**. Depois disso, corrija você mesmo o que for pequeno; se ainda faltar algo grande, relate ao Joel com o checklist.

Ajuste trivial (nome, import, typo) você mesmo corrige direto, sem nova rodada.

### 6. Commit
Com a auditoria fechada, faça o commit só dos arquivos da tarefa, com uma mensagem em pt-BR que diga o que mudou (ADR: siga a `nova-adr`, que manda commitar só a ADR). Nunca use `--no-verify`. Se um hook falhar, corrija a causa. O `.nemotron/` não entra no commit.

### 7. Conte ao Joel
Responda curto (ele lê pelo celular):
- o que foi feito e o commit;
- o checklist final (✅/❌);
- quantas rodadas foram e o que você mesmo ajustou.

## Ambiente
- Chave: `export OPENROUTER_API_KEY=...` no **topo** do `~/.bashrc`, antes do bloco que encerra shells não interativos. O script também lê dali.
- O `claude` filho roda com `--bare`: não carrega o CLAUDE.md global (`/home/debian/.claude/CLAUDE.md`, com dados da infraestrutura), memória, hooks nem skills. Recebe só o `CLAUDE.md` do projeto. Por isso, se a tarefa depende de uma skill (ex.: `nova-adr`), mande ler o caminho do `SKILL.md` no pedido.
