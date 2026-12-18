# Design

Arquivos prováveis: novo `modulos/turmas/dominio/erros.py` (ou constante em `dominio/turma.py`), `casos_de_uso/promover.py`, `casos_de_uso/inscrever.py`, `tests/unit/turmas/test_inscrever.py`, `tests/unit/turmas/test_promover.py`.

Abordagem: mover a constante, importar nos dois casos de uso. Não reexportar a duplicata. Se o card `turmas-aviso-promocao-fila` mexer em `promover.py`, fazer este antes para evitar conflito.
