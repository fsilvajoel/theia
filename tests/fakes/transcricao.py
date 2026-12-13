from dataclasses import dataclass, field

from tehia.shared.portas.transcricao import ErroTranscricao, TranscricaoPort
from tehia.shared.resultado import Err, Ok, Resultado


@dataclass
class FakeTranscricao(TranscricaoPort):
    """Transcrição falsa: devolve ``texto`` ou um erro tipado se ``erro``."""

    texto: str = ""
    erro: bool = False
    codigo_erro: str = "erro_transporte"
    chamadas: list[bytes] = field(default_factory=list)

    def transcrever(self, audio_bytes: bytes) -> Resultado[str, ErroTranscricao]:
        self.chamadas.append(audio_bytes)
        if self.erro:
            return Err(
                ErroTranscricao(
                    codigo=self.codigo_erro,
                    mensagem="Não foi possível contatar o serviço de transcrição. Tente de novo.",
                )
            )
        return Ok(self.texto)
