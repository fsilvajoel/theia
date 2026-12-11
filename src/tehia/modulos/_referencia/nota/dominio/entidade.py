from dataclasses import dataclass
from uuid import UUID, uuid4

from tehia.shared.entidade import Entidade
from tehia.shared.erros import Erro
from tehia.shared.resultado import Err, Ok, Resultado

from .erros import ConteudoVazio, TituloVazio
from .valor import Conteudo, Titulo


@dataclass(frozen=True, slots=True)
class NotaProps:
    id: UUID
    titulo: str
    conteudo: str


class Nota(Entidade):
    def __init__(self, props: NotaProps) -> None:
        self._props = props

    @property
    def id(self) -> UUID:
        return self._props.id

    @property
    def titulo(self) -> str:
        return self._props.titulo

    @property
    def titulo_vo(self) -> Titulo:
        return Titulo(self._props.titulo)

    @property
    def conteudo(self) -> str:
        return self._props.conteudo

    @property
    def conteudo_vo(self) -> Conteudo:
        return Conteudo(self._props.conteudo)

    @classmethod
    def criar(
        cls, titulo: str, conteudo: str, nota_id: UUID | None = None
    ) -> Resultado["Nota", list[Erro]]:
        """Cria uma Nota validando título e conteúdo, reunindo erros."""
        erros: list[Erro] = []
        if not titulo or not titulo.strip():
            erros.append(TituloVazio())
        if not conteudo or not conteudo.strip():
            erros.append(ConteudoVazio())
        if erros:
            return Err(erros)
        return Ok(
            cls(
                props=NotaProps(
                    id=nota_id or uuid4(),
                    titulo=titulo,
                    conteudo=conteudo,
                )
            )
        )
