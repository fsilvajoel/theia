"""6.2: o pedido de cutucada só vira comando com a flag ligada e o cadastro feito."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest

from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO, EtapaComando
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida

NOW = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)


class _Config:
    def __init__(self, enabled: bool) -> None:
        self._enabled = enabled

    def get(self, chave: str) -> str | None:
        return "true" if self._enabled and chave == "cutucada_ativa" else None


@pytest.mark.parametrize(
    ("enabled", "status", "text", "routed"),
    [
        (True, "ativo", "Cutucar alguém!", True),
        (True, "pausado", "convidar", True),
        (False, "ativo", "cutucar alguém", False),
        (True, "novo", "cutucar alguém", False),
        (True, "ativo", "convidar o dentista para o almoço", False),
    ],
)
async def test_nudge_command(enabled: bool, status: StatusUsuario, text: str, routed: bool) -> None:
    stage = EtapaComando(RegistroFluxos([], comandos=COMANDOS_PADRAO), _Config(enabled))
    user = UsuarioContexto(UsuarioId(uuid4()), status, "America/Sao_Paulo", "5511888880000")
    context = Contexto(usuario=user, agora=NOW, id_entrada="m1", flags={})
    message = MensagemRecebida(
        canal="evolution",
        remetente="5511888880000",
        id_externo="m1",
        tipo="texto",
        texto=text,
        encaminhada=False,
        recebida_em=NOW.isoformat(),
    )

    decision = await stage.aplicar(message, None, context)

    assert (decision is not None) is routed
