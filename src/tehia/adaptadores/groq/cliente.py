import httpx
from pydantic import SecretStr


class GroqCliente:
    def __init__(self, chave: SecretStr, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(
            base_url="https://api.groq.com/openai/v1",
            headers={"Authorization": f"Bearer {chave.get_secret_value()}"},
            timeout=httpx.Timeout(30.0),
            transport=transport,
        )

    def post(
        self,
        caminho: str,
        *,
        arquivos: dict[str, tuple[str, bytes, str]],
        dados: dict[str, str],
    ) -> httpx.Response:
        return self._http.post(caminho, files=arquivos, data=dados)

    def fechar(self) -> None:
        self._http.close()
