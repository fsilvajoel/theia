# Design

Arquivos prováveis: `tests/fakes/` (nova constante, p. ex. `telefones.py`) e os testes que hoje têm o número fixo (`grep -rl <telefone-de-teste> tests`).

Abordagem: substituição mecânica por constante importada; se algum teste depende do formato (DDI/DDD, comprimento), manter o formato válido com número fictício aprovado. Não mexer em `src`.
