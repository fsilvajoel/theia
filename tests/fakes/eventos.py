from dataclasses import dataclass, field

from tehia.shared.portas.eventos import EventoDominio, EventosPort


@dataclass
class FakeEventos(EventosPort):
    registrados: list[EventoDominio] = field(default_factory=list)

    async def registrar(self, evento: EventoDominio) -> None:
        self.registrados.append(evento)
