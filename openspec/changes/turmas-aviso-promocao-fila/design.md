# Design

Arquivos prováveis:
- `modulos/turmas/casos_de_uso/promover.py` (já devolve o promovido; manter sem commit).
- Novo job em `apps/worker/turmas.py` (já existe) que percorre turmas com vaga e fila, promove e envia o aviso.
- Texto novo em `modulos/conversa/textos/pt_br.toml` (`turmas.promovido`), conferido pelo Joel.
- Composição em `apps/worker/composicao.py`.

Abordagem: o job abre a transação, chama o caso de uso, faz commit e só então envia pelo `CanalPort` (padrão do check-in: a falha de uma pessoa não impede as demais). Reaproveitar `aguardar_espacamento`.
Confirmar antes de implementar onde a vaga abre (saída/exclusão) e se um job periódico basta.

## Decisões da implementação
- Nada chamava `PromoverNaTurma`; a vaga abre quando alguém apaga os dados. Gatilho: periódico `promover_fila_turma` (a cada 15 min), só na turma atual.
- Só promove entre 9h e 21h no fuso da pessoa, para o aviso não sair de madrugada.
- Quem está na fila ainda não terminou o cadastro (`novo`), então o aviso vale para qualquer status menos `pausado`. Pausado ou sem telefone é inscrito sem aviso (a ordem da fila não muda).
- Sem marca de "avisado" e sem migração: falha no envio é contada e registrada, não repetida.
