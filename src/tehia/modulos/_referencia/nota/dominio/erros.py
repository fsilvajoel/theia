from tehia.shared.erros import Erro


class TituloVazio(Erro):
    def __init__(self) -> None:
        super().__init__(codigo="nota.titulo_vazio", mensagem="O título não pode ser vazio.")


class ConteudoVazio(Erro):
    def __init__(self) -> None:
        super().__init__(codigo="nota.conteudo_vazio", mensagem="O conteúdo não pode ser vazio.")


class NotaNaoEncontrada(Erro):
    def __init__(self, nota_id: object) -> None:
        super().__init__(
            codigo="nota.nao_encontrada",
            mensagem=f"Nota com id {nota_id} não encontrada.",
        )
