from dataclasses import dataclass
from uuid import UUID

from tehia.modulos._referencia.nota.dominio.entidade import Nota
from tehia.modulos._referencia.nota.providers.repositorio import NotaRepositorio
from tehia.shared.erros import Erro
from tehia.shared.resultado import Err, Ok, Resultado


@dataclass(frozen=True, slots=True)
class CriarNotaIn:
    titulo: str
    conteudo: str


@dataclass(frozen=True, slots=True)
class CriarNotaOut:
    id: UUID
    titulo: str
    conteudo: str


class CriarNotaCasoDeUso:
    def __init__(self, repositorio: "NotaRepositorio") -> None:
        self._repositorio = repositorio

    def executar(self, entrada: CriarNotaIn) -> Resultado[CriarNotaOut, list[Erro]]:
        resultado = Nota.criar(entrada.titulo, entrada.conteudo)
        match resultado:
            case Ok(nota):
                self._repositorio.salvar(nota)
                return Ok(
                    CriarNotaOut(
                        id=nota.id,
                        titulo=nota.titulo,
                        conteudo=nota.conteudo,
                    )
                )
            case Err(erros):
                return Err(erros)
