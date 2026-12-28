"""Como dizer um horário: "hoje às 10:00", "sexta, 18/12 às 09:00", "daqui a 1 hora"."""

from datetime import datetime, timedelta
from typing import Final
from zoneinfo import ZoneInfo

_WEEKDAYS: Final = ("segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo")
_HOUR: Final = 60
_WEEK: Final = 7


def format_when(due: datetime, now: datetime, timezone: str) -> str:
    zone = ZoneInfo(timezone)
    local, today = due.astimezone(zone), now.astimezone(zone).date()
    clock = local.strftime("%H:%M")
    ahead = (local.date() - today).days
    if ahead == 0:
        return f"hoje às {clock}"
    if ahead == 1:
        return f"amanhã às {clock}"
    day = local.strftime("%d/%m")
    if 1 < ahead < _WEEK:
        return f"{_WEEKDAYS[local.weekday()]}, {day} às {clock}"
    return f"{day} às {clock}"


def format_delay(due: datetime, now: datetime, timezone: str) -> str | None:
    """Só para atrasos curtos e redondos ("daqui a 1 hora"); senão ``None``."""
    minutes = round((due - now) / timedelta(minutes=1))
    clock = due.astimezone(ZoneInfo(timezone)).strftime("%H:%M")
    if 0 < minutes < _HOUR:
        return f"daqui a {minutes} min (às {clock})"
    hours, rest = divmod(minutes, _HOUR)
    if rest or not 1 <= hours <= 12:  # noqa: PLR2004
        return None
    unit = "hora" if hours == 1 else "horas"
    return f"daqui a {hours} {unit} (às {clock})"
