"""Baixa o áudio de uma mensagem pela Evolution, só em memória, para a transcrição."""

import base64
import binascii

import httpx
import structlog

from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida

_log = structlog.get_logger()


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
        except httpx.HTTPStatusError as erro:
            return self._falhou(mensagem, "http", erro.response.status_code)
        except httpx.HTTPError:
            return self._falhou(mensagem, "http")
        try:
            dados: object = resposta.json()
        except ValueError:
            return self._falhou(mensagem, "json_invalido")
        if not isinstance(dados, dict):
            return self._falhou(mensagem, "json_invalido")
        bruto: object = dados.get("base64")
        if not isinstance(bruto, str) or not bruto:
            return self._falhou(mensagem, "base64_ausente")
        if len(bruto) > ((self._max_audio_bytes + 2) // 3) * 4:
            return self._falhou(mensagem, "grande_demais")
        try:
            audio = base64.b64decode(bruto, validate=True)
        except (binascii.Error, ValueError):
            return self._falhou(mensagem, "base64_invalido")
        if len(audio) > self._max_audio_bytes:
            return self._falhou(mensagem, "grande_demais")
        if not audio:
            return self._falhou(mensagem, "vazio")
        return audio

    @staticmethod
    def _falhou(mensagem: MensagemRecebida, codigo: str, status: int | None = None) -> None:
        """Registra a falha (só códigos e ids, nunca o conteúdo) e devolve None."""
        campos: dict[str, str | int] = {"codigo": codigo, "id_externo": mensagem.id_externo}
        if status is not None:
            campos["status"] = status
        _log.warning("audio.download_falhou", **campos)
        return None

    async def fechar(self) -> None:
        if self._owns_client:
            await self._client.aclose()
