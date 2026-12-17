"""``GET /g/{token}``: ranking só de leitura; qualquer outra coisa é 404 neutro."""

import re
from typing import Final, Protocol

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from tehia.modulos.guildas.casos_de_uso.guilds import GuildRanking

router = APIRouter()

_TOKEN: Final = re.compile(r"[A-Za-z0-9_-]{22,64}")
_HEADERS: Final = {
    "Cache-Control": "no-store",
    "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "X-Robots-Tag": "noindex, nofollow",
}


class RankingReader(Protocol):
    async def __call__(self, token: str) -> GuildRanking | None: ...


@router.get("/g/{token}", response_class=HTMLResponse)
async def guild_ranking(token: str, request: Request) -> HTMLResponse:
    reader: RankingReader | None = request.app.state.ranking_reader
    page = request.app.state.ranking_page
    ranking = None
    if reader is not None and _TOKEN.fullmatch(token):
        ranking = await reader(token)
    if ranking is None:
        return HTMLResponse(page.not_found(), status_code=404, headers=_HEADERS)
    return HTMLResponse(page.ranking(ranking), headers=_HEADERS)
