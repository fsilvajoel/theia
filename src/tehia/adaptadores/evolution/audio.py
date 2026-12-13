"""Baixa o áudio de uma mensagem pela Evolution, só em memória, para a transcrição."""

import base64
import binascii

import httpx

from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida


class BaixadorAudioEvolution:
    """Pede o base64 da mídia em ``/chat/getBase64FromMediaMessage``.

    Os bytes ficam só na memória e voltam para quem chamou; nada vai para
    disco, log ou banco. Qualquer falha devolve ``None`` (o motor responde
    "não consegui ouvir").
    """

    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._instance = settings.EVOLUTION_INSTANCE
        self._api_key = settings.EVOLUTION_API_KEY.get_secret_value()
        self._max_audio_bytes = settings.EVOLUTION_AUDIO_MAX_BYTES
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=settings.EVOLUTION_URL.rstrip("/"),
            timeout=httpx.Timeout(15.0),
            transport=transport,
        )

    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        if mensagem.tipo != "audio":
            return None
        corpo = {
            "message": {
                "key": {
                    "id": mensagem.id_externo,
                    "remoteJid": mensagem.remetente,
                    "fromMe": False,
                }
            },
            "convertToMp4": False,
        }
        try:
            resposta = await self._client.post(
                f"/chat/getBase64FromMediaMessage/{self._instance}",
                json=corpo,
                headers={"apikey": self._api_key},
            )
            resposta.raise_for_status()
            dados: object = resposta.json()
        except (httpx.HTTPError, ValueError):
            return None
        if not isinstance(dados, dict):
            return None
        bruto: object = dados.get("base64")
        if not isinstance(bruto, str) or not bruto:
            return None
        if len(bruto) > ((self._max_audio_bytes + 2) // 3) * 4:
            return None
        try:
            audio = base64.b64decode(bruto, validate=True)
        except (binascii.Error, ValueError):
            return None
        if len(audio) > self._max_audio_bytes:
            return None
        return audio or None

    async def fechar(self) -> None:
        if self._owns_client:
            await self._client.aclose()
