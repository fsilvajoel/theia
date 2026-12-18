# Aviso pelo canal na promoção da fila de espera

## Problema
`PromoverNaTurmaCasoDeUso` (`modulos/turmas/casos_de_uso/promover.py`) inscreve o primeiro da fila, mas devolve só o `UsuarioId`: ninguém avisa a pessoa. Além disso, nada no código chama esse caso de uso hoje (só os testes), então a promoção também não é disparada quando abre vaga.

## Resultado esperado
- Quando abre vaga e há fila, a pessoa promovida é inscrita e recebe uma mensagem pelo canal.
- Falha no envio não desfaz a inscrição; a falha é registrada e o job segue.
- O aviso respeita o espaçamento de envios e não vai para quem está pausado ou apagado.

## Fora do escopo
Mudar regras de vaga, tamanho da turma ou ordem da fila.

## Migração
Nenhuma prevista. Se for preciso marcar "avisado", usar faixa A (0023-0024).
