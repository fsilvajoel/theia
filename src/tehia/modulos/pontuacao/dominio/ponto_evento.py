from dataclasses import dataclass
from uuid import UUID, uuid4

from tehia.shared.peso_tarefa import PesoTarefa


@dataclass(frozen=True, slots=True)
class PontoEvento:
    id: UUID
    usuario_id: UUID
    tarefa_id: UUID
    mensagem_id: str | None
    pontos: PesoTarefa
    dia_local: str

    @classmethod
    def criar(
        cls,
        usuario_id: UUID,
        tarefa_id: UUID,
        pontos: PesoTarefa,
        dia_local: str,
        mensagem_id: str | None = None,
    ) -> "PontoEvento":
        return cls(
            id=uuid4(),
            usuario_id=usuario_id,
            tarefa_id=tarefa_id,
            mensagem_id=mensagem_id,
            pontos=pontos,
            dia_local=dia_local,
        )
