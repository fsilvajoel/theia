import time
from collections.abc import Sequence
from dataclasses import dataclass, field

from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Err, Ok, Resultado


@dataclass
class FakeIA:
    """IA falsa: devolve ``resposta`` (ou erro, ou espera ``atraso`` segundos)."""

    resposta: str = ""
    erro: bool = False
    excecao: bool = False
    atraso: float = 0.0
    chamadas: list[tuple[str, tuple[str, ...]]] = field(default_factory=list)

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        return Err(ErroIA(codigo="ia.nao_usado", mensagem="nao usado"))

    def classificar_intencao(
        self, texto: str, intencoes: Sequence[str]
    ) -> Resultado[str, ErroIA]:
        self.chamadas.append((texto, tuple(intencoes)))
        if self.atraso:
            time.sleep(self.atraso)
        if self.excecao:
            raise RuntimeError("falha de teste")
        if self.erro:
            return Err(ErroIA(codigo="ia.erro", mensagem="erro"))
        return Ok(self.resposta)
