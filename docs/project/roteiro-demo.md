# Roteiro de demonstração (5 minutos)

Para quem apresenta. Foram testados com WhatsApp de verdade: cadastro, anotação por texto, card, lembrete (resposta "Fiz") e resumo. **Ainda não testados:** o roteiro inteiro cronometrado, áudio, `RANKING` e a página no celular.

## Antes da reunião

- Use um número só para a demonstração. O `preparar` apaga dias, sequência e meta dessa conta.
- Use um banco limpo (`tehia_demo`). Os testes de integração gravam usuários ativos com números aleatórios no banco de desenvolvimento: o worker poderia escrever para desconhecidos.
- Ligue: `DEMO_ATIVA`, `GUILDAS_ATIVAS`, `CARDS_ATIVOS`, `FECHAMENTO_ATIVO`, `CUTUCADA_ATIVA`, `NUMERO_TEHIA` e `URL_PUBLICA`.
- Desligue o bloqueio das guildas: `GUILDAS_BLOQUEIO_DIA8=false`.
- O `preparar` cria a guilda de exemplo com 4 colegas fictícios e imprime o endereço da página.
- `URL_PUBLICA` precisa ser um endereço que o celular alcance. Sem ela, o ranking não traz o link da web.
- Ensaie uma vez inteiro no mesmo dia.

## Roteiro

| Min | O que dizer | O que fazer |
|---|---|---|
| 0:00 | "Todo mundo começa o ano com metas e para na primeira semana. A Tehia é uma secretária no WhatsApp: sem app para instalar." | Mostrar a conversa |
| 0:30 | "Entrar é mandar uma mensagem. Só entra quem quer." | Cadastro e consentimento (feitos antes, mostrar o histórico) |
| 1:00 | "Falo ou escrevo, e ela organiza." | Enviar uma tarefa por texto ou áudio |
| 1:45 | "Ela lembra e insiste com gentileza." | Disparar `lembrete`; responder "Fiz" |
| 2:30 | "Cada tarefa vale pontos. Sem culpa: falhou um dia, tem coringa." | Disparar `resumo` |
| 3:00 | "No dia 7 ela entrega algo para postar." | Disparar `card` |
| 3:45 | "E as pessoas puxam umas às outras. A guilda vê apelido e constância, nunca tarefas." | Mandar `RANKING` e abrir a página |
| 4:30 | "Turma 1 começa no dia 1 do Desafio, com 150 vagas." | Encerrar |

## Como subir nesta máquina

O `~/tehia-evolution/demo.sh` (fora do repositório) usa o banco `tehia_demo` e já liga as chaves da demonstração. A Evolution precisa estar no ar e a instância já aponta o webhook para a API.

```bash
cd ~/tehia-evolution
./demo.sh migrar     # só quando houver migração nova
./demo.sh api        # um terminal
./demo.sh worker     # outro terminal
```

A onda 4 já está na `main`: informe o checkout da `main` com `REPO=<caminho>` (o padrão do script ainda aponta para a worktree antiga `integracao/onda4`, que não existe mais). Ele não define `URL_PUBLICA`: sem isso, o ranking não traz um link que o celular abra.

## Comandos

```bash
./demo.sh demo preparar --telefone <telefone>
./demo.sh demo disparar --telefone <telefone> --evento lembrete
./demo.sh demo disparar --telefone <telefone> --evento resumo
./demo.sh demo disparar --telefone <telefone> --evento card
./demo.sh demo limpar   --telefone <telefone>
```

`<telefone>` é o valor gravado em `usuarios.telefone`, não o número digitado.

## O que esperar na tela

- Cada mensagem do bot leva de 3 a 6 segundos ("digitando..."), contra banimento. Conte com isso no tempo da fala.
- As opções chegam como lista numerada; responda com o número.
- O lembrete disparado usa uma tarefa de exemplo, não a que foi anotada na hora.
- Emoji ou "ok" sozinho recebem uma resposta curta de confirmação (PR #15).

## Se falhar na hora

Mostrar o ensaio do mesmo dia no histórico da conversa e a página do ranking no navegador.

## Não prometer

- O produto não está no ar e não tem usuários reais.
- A demonstração usa dados de exemplo.
- Plano pago e oferta não existem (o MVP é gratuito). O card do dia 21 existe, mas não está no roteiro.
- O protocolo de crise não entra nesta entrega: não apresentar a Tehia como apoio de saúde.
