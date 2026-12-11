from tehia.modulos._referencia.nota.dominio.entidade import Nota


class NotaRepositorioSqlAlchemy:
    def __init__(self, sessao: object) -> None:
        self._sessao = sessao

    def salvar(self, nota: Nota) -> None: ...

    def buscar_por_id(self, nota_id: object) -> Nota | None:
        return None
