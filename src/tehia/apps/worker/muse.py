"""Confirmação no WhatsApp a cada vínculo novo com o Muse (a API só enfileira)."""

from uuid import UUID

from procrastinate import App, RetryStrategy
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.usuario.infra.identidade import IdentidadeSQL
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.identidade import IdentidadePort
from tehia.shared.resultado import Err

# Mesmo nome que a API enfileira (``apps/api/muse/authorization_page.py``).
CONFIRM_LINK_TASK = "confirmar_vinculo_muse"


async def confirm_link(
    identity: IdentidadePort, channel: CanalPort, texts: Textos, user_id: UsuarioId
) -> None:
    """Envia o aviso; quem já apagou os dados não recebe nada."""
    user = await identity.por_id(user_id)
    if user is None:
        return
    text = texts.renderizar("muse.vinculo.confirmacao")
    if isinstance(text, Err):
        raise RuntimeError(text.erro.codigo)
    sent = await channel.enviar_texto(user.destino, text.valor)
    if isinstance(sent, Err):
        raise RuntimeError(sent.erro.codigo)


def register_link_confirmation(
    app: App, engine: AsyncEngine, channel: CanalPort, texts: Textos
) -> None:
    """Independe da flag: um vínculo já criado sempre é avisado."""

    @app.task(
        name=CONFIRM_LINK_TASK,
        queue="default",
        retry=RetryStrategy(max_attempts=3, wait=30),
    )
    async def confirmar_vinculo_muse(usuario_id: str) -> None:
        async with AsyncSession(engine) as session:
            await confirm_link(IdentidadeSQL(session), channel, texts, UsuarioId(UUID(usuario_id)))
