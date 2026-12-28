# Tarefa criada na web: horário e aviso no WhatsApp

Versão aprovada pelo dono em 28/12. Flag `AVISOS_WEB_ATIVOS` (desligada; exige `LIGAR_WHATSAPP_ATIVO`).

## O que a pessoa tem
- Horário opcional ao anotar no portal; a lista mostra o horário e destaca "agora" e "passou".
- Em **Conta**, depois de ligar o número, a chave dos avisos (desligada por padrão).
- **Resumo** do que anotou e **lembrete** no horário.

## Regras
| Regra | Valor |
|---|---|
| Quem recebe | conta ativa, número ligado, avisos ligados; só tarefas da web criadas depois de ligar |
| Espera sem tarefa nova | 10 min |
| Teto desde a primeira tarefa do lote | 30 min |
| Resumos por dia | até 3; o excedente entra no primeiro do dia seguinte |
| Idade máxima no resumo | 24 h |
| Itens listados | 5, depois "e mais N" |
| Silêncio | 21h–8h no fuso da conta, só no resumo |
| Lembrete | no horário escolhido, também no silêncio |
| Agrupamento | o que vence até 5 min depois da primeira: uma mensagem, sem resposta numerada |
| Uma tarefa só | fluxo de lembrete (Fiz / Adiar 15 min / Hoje não, até 3 toques) |
| Atraso máximo | 30 min; passou, não envia |

Concluir ou descartar antes do envio cancela. Desligar o WhatsApp desliga os avisos. PAUSAR silencia.

## Como funciona
Uma varredura por minuto no worker (`apps/worker/web_notices.py`) lê `tarefas`; não há job agendado
por tarefa. Cada envio é marcado antes de sair (`aviso_criacao_em`, `aviso_hora_em`) e a marca é
desfeita se o canal recusar. O lembrete de uma tarefa entra na fila como o primeiro toque do fluxo
existente. Opt-in: `usuarios.aviso_web_desde`.

## API
- `POST /api/tarefas`: `due` opcional (ISO com fuso; passado ou mais de um ano: 422).
- `GET /api/tarefas`: cada item pode trazer `due`.
- `GET` e `POST /api/avisos-whatsapp`: `{linked, on}` e `{on}`; 409 `whatsapp_nao_ligado`.

## Fora
Editar tarefa na web, horário no Muse, e-mail e push no PWA.
