from collections.abc import Sequence
from datetime import datetime, time

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados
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
    """Apaga tudo do usuário numa única transação (sem crypto-shredding). Idempotente.

    Cada dono de dados entra como um ``ApagadorDadosPort``, ligado em ``apps``;
    a linha de ``usuarios`` sai por último.

    ``require_account`` é para quem acabou de ver a conta (WhatsApp e web): se ela sumiu até
    a trava (juntada a outra, por exemplo), devolve ``usuario_inexistente`` em vez de dizer
    que apagou.
    """

    def __init__(self, sessao: AsyncSession, apagadores: Sequence[ApagadorDadosPort]) -> None:
        self._sessao = sessao
        self._apagadores = tuple(apagadores)

    async def __call__(
        self, usuario_id: UsuarioId, *, require_account: bool = False
    ) -> Resultado[None, list[Erro]]:
        try:
            resultado = await self._sessao.execute(
                select(UsuarioModelo.canal, UsuarioModelo.telefone)
                .where(UsuarioModelo.id == usuario_id)
                .with_for_update()
            )
            linha = resultado.one_or_none()
            if linha is None and require_account:
                await self._sessao.rollback()
                return Err([Erro("usuario_inexistente", "Usuário não encontrado.")])
            titular = TitularDados(
                usuario_id=usuario_id,
                canal=None if linha is None else linha.canal,
                telefone=None if linha is None else linha.telefone,
            )
            for apagador in self._apagadores:
                await apagador.apagar(titular)
            await self._sessao.execute(delete(UsuarioModelo).where(UsuarioModelo.id == usuario_id))
            await self._sessao.commit()
        except Exception:
            await self._sessao.rollback()
            raise
        return Ok(None)
