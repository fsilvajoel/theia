from dataclasses import dataclass, field

from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise


@dataclass
class FakeDetectorCrise(DetectorCrisePort):
    sinais_por_texto: dict[str, SinalCrise] = field(default_factory=dict)

    def detectar(self, texto: str) -> SinalCrise | None:
        return self.sinais_por_texto.get(texto)
