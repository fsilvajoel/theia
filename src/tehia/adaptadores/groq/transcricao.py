import httpx

from tehia.adaptadores.groq.cliente import GroqCliente
from tehia.shared.portas.transcricao import ErroTranscricao
from tehia.shared.resultado import Err, Ok, Resultado

# Sem implementar fallback para outro provedor: a troca, se necessária,
# acontece pela porta TranscricaoPort, sem mudar quem a consome.


class GroqTranscricao:
    def __init__(self, cliente: GroqCliente) -> None:
        self._cliente = cliente

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        try:
            resposta = self._cliente.post(
                "/audio/transcriptions",
                arquivos={"file": ("audio.ogg", audio_bytes, "audio/ogg")},
                dados={"model": "whisper-large-v3-turbo", "language": "pt"},
            )
        except httpx.TimeoutException:
            return Err(
                ErroTranscricao(
                    codigo="tempo_esgotado",
                    mensagem="A transcrição demorou demais. Tente de novo.",
                )
            )
        except httpx.HTTPError:
            return Err(
                ErroTranscricao(
                    codigo="erro_transporte",
                    mensagem=("Não foi possível contatar o serviço de transcrição. Tente de novo."),
                )
            )
        if resposta.status_code == 429:
            return Err(
                ErroTranscricao(
                    codigo="cota_excedida",
                    mensagem=("Limite de uso da transcrição atingido. Tente de novo mais tarde."),
                )
            )
        if resposta.status_code >= 400:
            return Err(
                ErroTranscricao(
                    codigo="erro_http",
                    mensagem=(
                        f"A transcrição falhou (status {resposta.status_code}). Tente de novo."
                    ),
                )
            )
        try:
            conteudo: object = resposta.json()
        except ValueError:
            return Err(
                ErroTranscricao(
                    codigo="resposta_invalida",
                    mensagem="A resposta do serviço de transcrição não é válida.",
                )
            )
        if not isinstance(conteudo, dict):
            return Err(
                ErroTranscricao(
                    codigo="resposta_invalida",
                    mensagem="A resposta do serviço de transcrição não é válida.",
                )
            )
        texto: object = conteudo.get("text")
        if not isinstance(texto, str):
            return Err(
                ErroTranscricao(
                    codigo="sem_texto",
                    mensagem="A transcrição voltou sem texto. Tente de novo.",
                )
            )
        return Ok(texto)
