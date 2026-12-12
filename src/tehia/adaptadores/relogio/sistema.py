from datetime import UTC, datetime

from tehia.shared.portas.relogio import RelogioPort


class RelogioSistema(RelogioPort):
    """Relógio de parede em UTC (com fuso); o fuso do usuário fica com o domínio."""

    def agora(self) -> datetime:
        return datetime.now(UTC)
