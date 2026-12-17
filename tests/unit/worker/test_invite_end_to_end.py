"""6.3: ponta a ponta simulado, do pedido de cutucada à entrada atribuída pelo código."""

import re
from dataclasses import replace
from urllib.parse import parse_qs, urlsplit

from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.invites import FakeInviteRepository
from tests.unit.worker.test_composicao import AGORA, _portas

from tehia.apps.worker.composicao import montar_processador
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.cutucada.casos_de_uso.invites import InviteService
from tehia.shared.portas.canal import MensagemRecebida

INVITER = "5511988887777"
FRIEND = "5511977776666"
CONFIG = {"cutucada_ativa": "true", "numero_tehia": "5511999990000"}


class _Scenario:
    def __init__(self) -> None:
        portas, _, _, _ = _portas()
        self.channel = FakeCanal()
        self.identity = FakeIdentidade()
        self.repository = FakeInviteRepository()
        self.processor = montar_processador(
            replace(
                portas,
                canal=self.channel,
                identidade=self.identity,
                invites=InviteService(self.repository),
                config=FakeConfiguracao(dict(CONFIG)),
            )
        )
        self._count = 0

    async def send(self, sender: str, text: str) -> list[tuple[str, str]]:
        """Entrega a mensagem e devolve só o que a Tehia enviou por causa dela."""
        self._count += 1
        before = len(self.channel.mensagens_enviadas), len(self.channel.perguntas_feitas)
        await self.processor.executar(
            MensagemRecebida(
                canal="evolution",
                id_externo=f"invite-{self._count}",
                remetente=sender,
                tipo="texto",
                texto=text,
                encaminhada=False,
                recebida_em=AGORA.isoformat(),
            )
        )
        sent = self.channel.mensagens_enviadas[before[0] :]
        asked = self.channel.perguntas_feitas[before[1] :]
        return sent + [(destination, question) for destination, _, question, _ in asked]


def _command_inside(nudge: str) -> str:
    """Faz o papel do amigo: abre o link de compartilhar e toca no link de entrada."""
    share = re.search(r"https://wa\.me/\?text=\S+", nudge)
    assert share is not None
    [message] = parse_qs(urlsplit(share.group()).query)["text"]
    entry = re.search(r"https://wa\.me/\d+\?text=\S+", message)
    assert entry is not None
    [command] = parse_qs(urlsplit(entry.group()).query)["text"]
    return command


async def test_friend_who_enters_with_the_code_is_attributed_to_the_inviter() -> None:
    scenario = _Scenario()
    await scenario.identity.set_status("evolution", INVITER, "ativo", AGORA)
    inviter = await scenario.identity.identificar("evolution", INVITER, AGORA)

    [(destination, nudge)] = await scenario.send(INVITER, "cutucar alguém")
    assert destination == INVITER
    command = _command_inside(nudge)
    assert command.startswith("ENTRAR ")

    await scenario.send(FRIEND, command)
    assert scenario.repository.entries == {}  # nada antes do aceite
    await scenario.send(FRIEND, "1")

    friend = await scenario.identity.identificar("evolution", FRIEND, AGORA)
    assert scenario.repository.entries == {friend.id: inviter.id}


async def test_refusing_consent_records_no_attribution() -> None:
    scenario = _Scenario()
    await scenario.identity.set_status("evolution", INVITER, "ativo", AGORA)
    [(_, nudge)] = await scenario.send(INVITER, "convidar")

    await scenario.send(FRIEND, _command_inside(nudge))
    await scenario.send(FRIEND, "2")

    assert scenario.repository.entries == {}


async def test_asking_tehia_to_send_it_never_writes_to_the_friend() -> None:
    scenario = _Scenario()
    await scenario.identity.set_status("evolution", INVITER, "ativo", AGORA)

    sent = await scenario.send(INVITER, f"manda você para o {FRIEND}")

    assert [destination for destination, _ in sent] == [INVITER, INVITER]
    assert sent[0][1] == Textos.carregar().textos["cutucada.quem_envia"]
    assert "https://wa.me/?text=" in sent[1][1]
