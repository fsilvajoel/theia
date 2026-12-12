from collections.abc import Sequence

import httpx

from tehia.settings import Settings


class EvolutionCliente:
    def __init__(
        self,
        settings: Settings,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._base_url = "http://evolution:8080"
        self._api_key = settings.EVOLUTION_API_KEY.get_secret_value()
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={"apikey": self._api_key},
            timeout=httpx.Timeout(5.0),
            transport=transport,
        )

    async def enviar_mensagem(self, numero: str, texto: str) -> httpx.Response:
        return await self._client.post(
            "/message/sendText/tehia",
            json={"number": numero, "text": texto},
        )

    async def enviar_enquete(
        self, numero: str, titulo: str, opcoes: Sequence[str]
    ) -> httpx.Response:
        return await self._client.post(
            "/message/sendPoll/tehia",
            json={
                "number": numero,
                "name": titulo,
                "selectableCount": 1,
                "values": list(opcoes),
            },
        )

    async def fechar(self) -> None:
        await self._client.aclose()
