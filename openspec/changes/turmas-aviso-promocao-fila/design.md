# Design

Arquivos prováveis:
- `modulos/turmas/casos_de_uso/promover.py` (já devolve o promovido; manter sem commit).
- Novo job em `apps/worker/turmas.py` (já existe) que percorre turmas com vaga e fila, promove e envia o aviso.
- Texto novo em `modulos/conversa/textos/pt_br.toml` (`turmas.promovido`), conferido pelo Joel.
- Composição em `apps/worker/composicao.py`.

Abordagem: o job abre a transação, chama o caso de uso, faz commit e só então envia pelo `CanalPort` (padrão do check-in: a falha de uma pessoa não impede as demais). Reaproveitar `aguardar_espacamento`.
Confirmar antes de implementar onde a vaga abre (saída/exclusão) e se um job periódico basta.
