"""Liga os comandos do Muse ao repositório: gera o código e guarda só o HMAC dele."""

from datetime import datetime

from tehia.modulos.comandos.fluxos.muse import FluxoMuse, FluxoMuseSair
from tehia.modulos.muse.dominio.credentials import LINK_CODE_TTL, digest, generate_link_code
from tehia.modulos.muse.providers.repository import MuseRepository
from tehia.shared.ids import UsuarioId


def build_muse_flows(
    repository: MuseRepository, secret: str | None, *, single_game: bool = False
) -> tuple[FluxoMuse, FluxoMuseSair]:
    """Sem ``secret`` (conector desligado), só ``MUSE SAIR`` é alcançável."""

    async def create_code(user_id: UsuarioId, now: datetime) -> str:
        if secret is None:
            raise RuntimeError("muse.sem_segredo")
        code = generate_link_code()
        await repository.replace_link_code(user_id, digest(secret, code), now + LINK_CODE_TTL, now)
        return code

    return FluxoMuse(create_code, single_game=single_game), FluxoMuseSair(repository.unlink)
