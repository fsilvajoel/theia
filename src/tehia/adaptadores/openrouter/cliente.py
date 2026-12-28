import httpx
from pydantic import SecretStr

URL_BASE = "https://openrouter.ai/api/v1"
# Por modelo: a pessoa espera na conversa e o job segura o worker.
TEMPO_POR_MODELO = httpx.Timeout(8.0, connect=3.0)


class OpenRouterCliente:
    """Cliente HTTP síncrono da OpenRouter.

    A chave fica só no cabeçalho da requisição: nunca aparece em
    ``repr``, ``str`` ou log.
    """

    def __init__(self, chave: SecretStr, transport: httpx.BaseTransport | None = None) -> None:
        self._http = httpx.Client(
            base_url=URL_BASE,
            headers={"Authorization": f"Bearer {chave.get_secret_value()}"},
            timeout=TEMPO_POR_MODELO,
            transport=transport,
        )

    def post_chat_completions(self, corpo: dict[str, object]) -> httpx.Response:
        return self._http.post("/chat/completions", json=corpo)

    def fechar(self) -> None:
        self._http.close()

    def __repr__(self) -> str:
        return f"OpenRouterCliente(base_url={URL_BASE!r})"
