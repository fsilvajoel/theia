from datetime import datetime, time

from sqlalchemy import delete, update
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok, Resultado


class ConcluirOnboarding:
    """Grava nome, horário do check-in e consentimento e ativa o usuário.

    Satisfaz o callable ``concluir`` do fluxo de onboarding. Nome e
    telefone nunca vão para mensagem de erro nem para log.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def __call__(
        self,
        usuario_id: UsuarioId,
        nome: str,
        horario_checkin: time,
        consentiu_em: datetime,
    ) -> Resultado[None, list[Erro]]:
        resultado = await self._sessao.execute(
            update(UsuarioModelo)
            .where(UsuarioModelo.id == usuario_id)
            .values(
                nome=nome,
                horario_checkin=horario_checkin,
                consentiu_em=consentiu_em,
                status="ativo",
            )
        )
        if resultado.rowcount == 0:  # type: ignore[attr-defined]
            await self._sessao.rollback()
            return Err([Erro("usuario_inexistente", "Usuário não encontrado.")])
        await self._sessao.commit()
        return Ok(None)


class ApagarDadosUsuario:
    """Apaga as linhas do usuário (sem crypto-shredding). Idempotente."""

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def __call__(self, usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
        await self._sessao.execute(delete(UsuarioModelo).where(UsuarioModelo.id == usuario_id))
        await self._sessao.commit()
        return Ok(None)
