"""Porta do cartão de retrospectiva do desafio: o que entra e o formato da imagem."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class CardFormat(StrEnum):
    TALL = "alto"  # 1080x1920
    SQUARE = "quadrado"  # 1080x1080


@dataclass(frozen=True, slots=True)
class ChallengeCardContent:
    title: str  # "Leitura · 21 dias"
    period: str  # "03/02 a 23/02"
    headline: str  # "Juntos somamos 68 dias ativos" | "Fizemos 21 dias de Leitura"
    goal_reached: bool  # desenha "Meta batida"
    nicknames: tuple[str, ...]  # ordem alfabética, até 10; vazia: sem a linha "Com"
    my_points: str | None  # "Marquei 14 de 21 dias"
    site: str | None


class ChallengeCardRendererPort(Protocol):
    def render(self, content: ChallengeCardContent, card_format: CardFormat) -> bytes: ...
