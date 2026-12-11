from datetime import UTC, datetime
from zoneinfo import ZoneInfo


def dia_local(instante: datetime, fuso: str = "America/Sao_Paulo") -> str:
    """Devolve a data local (YYYY-MM-DD) de um instante em UTC, no fuso dado."""
    if instante.tzinfo is None:
        instante = instante.replace(tzinfo=UTC)
    zona = ZoneInfo(fuso)
    return instante.astimezone(zona).date().isoformat()


def agora_utc() -> datetime:
    """Devolve o instante atual em UTC."""
    return datetime.now(UTC)
