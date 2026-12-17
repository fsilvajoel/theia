# Roteiro de demonstração (5 minutos)

Para quem apresenta. Ainda **não ensaiado** com WhatsApp de verdade.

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
| 4:30 | "Turma 1 começa em 02/01, com 150 vagas." | Encerrar |

## Comandos

```bash
python -m tehia.apps.worker.demo preparar  --telefone <número>
python -m tehia.apps.worker.demo disparar  --telefone <número> --evento lembrete
python -m tehia.apps.worker.demo disparar  --telefone <número> --evento resumo
python -m tehia.apps.worker.demo disparar  --telefone <número> --evento card
python -m tehia.apps.worker.demo limpar    --telefone <número>
```

A forma de subir API, worker e webhook nesta máquina será anotada aqui depois do primeiro ensaio.

## Se falhar na hora

Mostrar o ensaio do mesmo dia no histórico da conversa e a página do ranking no navegador.

## Não prometer

- O produto não está no ar e não tem usuários reais.
- A demonstração usa dados de exemplo.
- Plano pago, oferta e card do dia 21 ainda não existem.
- O protocolo de crise não entra nesta entrega: não apresentar a Tehia como apoio de saúde.
