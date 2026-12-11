from typing import Protocol

from tehia.modulos._referencia.nota.dominio.entidade import Nota


class NotaRepositorio(Protocol):
    def salvar(self, nota: Nota) -> None: ...

    def buscar_por_id(self, nota_id: object) -> Nota | None: ...
