from collections.abc import Mapping

from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise


class FakeDetectorCrise(DetectorCrisePort):
    def __init__(self, termos: Mapping[str, SinalCrise] | None = None) -> None:
        self.termos: dict[str, SinalCrise] = {}
        if termos is not None:
            for termo, sinal in termos.items():
                self.termos[termo.lower()] = sinal

    def detectar(self, texto: str) -> SinalCrise | None:
        texto_minusculo = texto.lower()
        for termo, sinal in self.termos.items():
            if termo and termo in texto_minusculo:
                return sinal
        return None
