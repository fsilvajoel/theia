import base64
import random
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

_TIMEOUT_TEXTO = 5.0
# O envio de imagem sobe o arquivo inteiro e demora mais que um texto.
_TIMEOUT_IMAGEM = 30.0


class EvolutionCliente(CanalPort):
    def __init__(
        self,
        settings: Settings,
        client: httpx.AsyncClient | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
        atraso: tuple[float, float] | None = None,
    ) -> None:
        self._atraso = atraso
        self._instance = settings.EVOLUTION_INSTANCE
        self._enquete_ativa = settings.ENQUETE_ATIVA
        self._api_key = settings.EVOLUTION_API_KEY.get_secret_value()
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(
            base_url=settings.EVOLUTION_URL.rstrip("/"),
            timeout=httpx.Timeout(_TIMEOUT_TEXTO),
            transport=transport,
        )

    async def _enviar(
        self, rota: str, corpo: dict[str, object], limite: float = _TIMEOUT_TEXTO
    ) -> httpx.Response:
        """Envia com atraso sorteado: resposta instantânea em série derruba o número."""
        if self._atraso is not None:
            # A Evolution mostra "digitando..." e só responde depois; o limite soma a espera.
            espera = random.uniform(*self._atraso)  # noqa: S311 (ritmo, não é segredo)
            corpo = {**corpo, "delay": round(espera * 1000)}
            limite += espera
        return await self._client.post(
            f"/message/{rota}/{self._instance}",
            json=corpo,
            headers={"apikey": self._api_key},
            timeout=httpx.Timeout(limite),
        )

    async def enviar_mensagem(self, numero: str, texto: str) -> httpx.Response:
        return await self._enviar("sendText", {"number": numero, "text": texto})

    async def enviar_enquete(
        self, numero: str, titulo: str, opcoes: Sequence[str]
    ) -> httpx.Response:
        return await self._enviar(
            "sendPoll",
            {"number": numero, "name": titulo, "selectableCount": 1, "values": list(opcoes)},
        )

    async def enviar_imagem(
        self, destino: str, imagem: bytes, legenda: str
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        try:
            # Evolution v2: ``media`` aceita URL ou base64 puro (sem prefixo ``data:``).
            resposta = await self._enviar(
                "sendMedia",
                {
                    "number": destino,
                    "mediatype": "image",
                    "mimetype": "image/png",
                    "media": base64.b64encode(imagem).decode("ascii"),
                    "fileName": "tehia-card.png",
                    "caption": legenda,
                },
                _TIMEOUT_IMAGEM,
            )
        except httpx.HTTPError:
            return Err(ErroCanal(codigo="canal.falha_envio", mensagem="falha ao enviar imagem"))
        return _recibo(resposta, destino)

    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        try:
            resposta = await self.enviar_mensagem(destino, texto)
        except httpx.HTTPError:
            return Err(ErroCanal(codigo="canal.falha_envio", mensagem="falha ao enviar mensagem"))
        return _recibo(resposta, destino)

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
        if self._enquete_ativa:
            enquete = await self._enviar_enquete(destino, texto, opcoes)
            if enquete is not None:
                return enquete
        # Reserva numerada: a resposta "1", "2"... é lida por código, sem IA.
        mensagem = f"{texto}\n" + "\n".join(
            f"{numero}. {opcao}" for numero, opcao in enumerate(opcoes, start=1)
        )
        return await self.enviar_texto(destino, mensagem)

    async def _enviar_enquete(
        self, destino: str, texto: str, opcoes: tuple[str, ...]
    ) -> Resultado[ReciboEnvio, ErroCanal] | None:
        """Envia a enquete; ``None`` se a Evolution falhar (quem chama usa a reserva)."""
        # Os números vão no título para a resposta digitada também valer.
        titulo = f"{texto}\n" + " · ".join(
            f"{numero} {opcao}" for numero, opcao in enumerate(opcoes, start=1)
        )
        try:
            resposta = await self.enviar_enquete(destino, titulo, opcoes)
            resposta.raise_for_status()
            corpo = resposta.json()
        except (httpx.HTTPError, ValueError):
            return None
        chave_obj = corpo.get("key") if isinstance(corpo, dict) else None
        id_obj = chave_obj.get("id") if isinstance(chave_obj, dict) else None
        if not isinstance(id_obj, str) or not id_obj:
            return None
        return Ok(ReciboEnvio(id_externo=id_obj, destino=destino, enviado_em=_agora()))

    def normalizar(self, payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada:
        return normalizar(payload)

    async def fechar(self) -> None:
        if self._owns_client:
            await self._client.aclose()


def _recibo(resposta: httpx.Response, destino: str) -> Resultado[ReciboEnvio, ErroCanal]:
    try:
        resposta.raise_for_status()
        corpo = resposta.json()
    except (httpx.HTTPError, ValueError):
        return Err(ErroCanal(codigo="canal.falha_envio", mensagem="falha ao enviar mensagem"))

    chave_obj = corpo.get("key") if isinstance(corpo, dict) else None
    chave = chave_obj if isinstance(chave_obj, dict) else {}
    id_obj = chave.get("id")
    if not isinstance(id_obj, str) or not id_obj:
        return Err(ErroCanal(codigo="canal.resposta_invalida", mensagem="resposta sem id de envio"))

    return Ok(ReciboEnvio(id_externo=id_obj, destino=destino, enviado_em=_agora()))


def _agora() -> str:
    return datetime.now(UTC).isoformat()
