from dataclasses import replace

from tehia.apps.worker.consented_audio import ConsentedAudioDownloader
from tehia.shared.portas.canal import MensagemRecebida

MESSAGE = MensagemRecebida(
    canal="whatsapp",
    id_externo="a1",
    remetente="5511999999999",
    tipo="audio",
    texto="",
    encaminhada=False,
    recebida_em="2026-12-28T12:00:00Z",
)


class FakeDownloader:
    def __init__(self) -> None:
        self.downloaded: list[str] = []

    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        self.downloaded.append(mensagem.id_externo)
        return b"audio"


async def test_downloads_only_for_who_accepted_the_terms() -> None:
    inner = FakeDownloader()

    async def has_consent(channel: str, sender: str) -> bool:
        return sender == MESSAGE.remetente

    downloader = ConsentedAudioDownloader(inner, has_consent)
    assert await downloader.baixar(replace(MESSAGE, remetente="5511888888888")) is None
    assert inner.downloaded == []
    assert await downloader.baixar(MESSAGE) == b"audio"
    assert inner.downloaded == ["a1"]
