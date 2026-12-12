from collections.abc import Sequence
from datetime import UTC, datetime

import httpx

from tehia.settings import Settings
from tehia.shared.portas.canal import (
    CanalPort,
    ErroCanal,
    Ignorada,
    MensagemRecebida,
    ReciboEnvio,
    RespostaOpcao,
)
from tehia.shared.resultado import Err, Ok, Resultado

from .normalizador import normalizar


class EvolutionCliente(CanalPort):
    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._instance = settings.EVOLUTION_INSTANCE
        self._api_key = settings.EVOLUTION_API_KEY.get_secret_value()
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=settings.EVOLUTION_URL.rstrip("/"),
            timeout=httpx.Timeout(5.0),
            transport=transport,
        )

    async def enviar_mensagem(self, numero: str, texto: str) -> httpx.Response:
        return await self._client.post(
            f"/message/sendText/{self._instance}",
            json={"number": numero, "text": texto},
            headers={"apikey": self._api_key},
        )

    async def enviar_enquete(
        self, numero: str, titulo: str, opcoes: Sequence[str]
    ) -> httpx.Response:
        return await self._client.post(
            f"/message/sendPoll/{self._instance}",
            json={
                "number": numero,
                "name": titulo,
                "selectableCount": 1,
                "values": list(opcoes),
            },
            headers={"apikey": self._api_key},
        )

    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        try:
            resposta = await self.enviar_mensagem(destino, texto)
            resposta.raise_for_status()
            corpo = resposta.json()
        except (httpx.HTTPError, ValueError):
            return Err(ErroCanal(codigo="canal.falha_envio", mensagem="falha ao enviar mensagem"))

        chave_obj = corpo.get("key") if isinstance(corpo, dict) else None
        chave = chave_obj if isinstance(chave_obj, dict) else {}
        id_obj = chave.get("id")
        if not isinstance(id_obj, str) or not id_obj:
            return Err(
                ErroCanal(codigo="canal.resposta_invalida", mensagem="resposta sem id de envio")
            )

        return Ok(
            ReciboEnvio(
                id_externo=id_obj,
                destino=destino,
                enviado_em=datetime.now(UTC).isoformat(),
            )
        )

    async def perguntar(
        self,
        destino: str,
        pergunta_id: str,
        texto: str,
        opcoes: tuple[str, ...],
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        if not 2 <= len(opcoes) <= 4:
            return Err(
                ErroCanal(codigo="canal.opcoes_invalidas", mensagem="pergunta requer 2 a 4 opcoes")
            )
        mensagem = f"{texto}\n" + "\n".join(
            f"{numero}. {opcao}" for numero, opcao in enumerate(opcoes, start=1)
        )
        return await self.enviar_texto(destino, mensagem)

    def normalizar(self, payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada:
        return normalizar(payload)

    async def fechar(self) -> None:
        if self._owns_client:
            await self._client.aclose()
