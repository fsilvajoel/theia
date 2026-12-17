from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.turmas import SituacaoVaga
from tehia.shared.resultado import Ok, Resultado


async def reservar_vaga_livre(usuario_id: UsuarioId) -> Resultado[SituacaoVaga, list[Erro]]:
    return Ok(SituacaoVaga.GARANTIDA)
