"""Saldo do limite da chave do OpenRouter (``GET /api/v1/key``)."""

import httpx
from pydantic import BaseModel, SecretStr

from tehia.adaptadores.openrouter.cliente import URL_BASE

_TIMEOUT_SECONDS = 5.0


class _KeyData(BaseModel):
    # Sem padrão: resposta sem os campos é erro de leitura, não "chave sem limite".
    limit: float | None
    limit_remaining: float | None


class _KeyResponse(BaseModel):
    data: _KeyData


class OpenRouterKeyBalance:
    def __init__(self, key: SecretStr, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._key = key
        self._transport = transport

    async def remaining_fraction(self) -> float | None:
        """Fração do limite ainda disponível; ``None`` se a chave não tem limite.

        Levanta erro quando não dá para medir.
        """
        async with httpx.AsyncClient(
            base_url=URL_BASE,
            headers={"Authorization": f"Bearer {self._key.get_secret_value()}"},
            timeout=_TIMEOUT_SECONDS,
            transport=self._transport,
        ) as http:
            response = await http.get("/key")
        response.raise_for_status()
        data = _KeyResponse.model_validate_json(response.content).data
        if data.limit is None:
            return None
        if data.limit_remaining is None:
            raise ValueError("limite sem saldo informado")
        return data.limit_remaining / data.limit if data.limit > 0 else 0.0
