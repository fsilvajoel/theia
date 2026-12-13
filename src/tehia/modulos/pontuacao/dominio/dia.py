from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from tehia.modulos.pontuacao.dominio.sequencia import Situacao


@dataclass(frozen=True, slots=True)
class Dia:
    """Um dia local da pessoa. Sem ``fechado_em``, só a meta está definida."""

    usuario_id: UUID
    dia: date
    meta: int
    pontos: int = 0
    situacao: Situacao | None = None
    fechado_em: datetime | None = None
    resumo_enviado_em: datetime | None = None

    @property
    def na_meta(self) -> bool:
        return self.pontos >= self.meta
