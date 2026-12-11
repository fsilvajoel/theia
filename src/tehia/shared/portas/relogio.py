from datetime import datetime
from typing import Protocol


class RelogioPort(Protocol):
    def agora(self) -> datetime: ...
