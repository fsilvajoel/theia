from tehia.modulos._referencia.nota.providers.dto import NotaDTO


class NotaQuerySql:
    def __init__(self, sessao: object) -> None:
        self._sessao = sessao

    def buscar_por_id(self, nota_id: object) -> NotaDTO | None:
        return None
