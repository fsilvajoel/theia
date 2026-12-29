"""Cartão da retrospectiva pela web, sobre Postgres."""

from collections.abc import AsyncIterator
from dataclasses import replace
from datetime import timedelta
from io import BytesIO
from urllib.parse import unquote

import pytest
from PIL import Image

from tehia.apps.api.web import composicao as web_composition
from tehia.modulos.cards.infra.challenge_renderer import ChallengeCardRenderer
from tehia.shared.portas.challenge_card import CardFormat, ChallengeCardContent
from tests.integracao.web.support import TODAY, World, group, open_world, web_settings

pytestmark = pytest.mark.integracao

MARKER = "segredo-marcador 07:45 37 paginas"
# Desafio de 7 dias: último em TODAY + 6, cartão em TODAY + 8.
AVAILABLE_FROM = (TODAY + timedelta(days=8)).isoformat()


class SpyRenderer(ChallengeCardRenderer):
    def __init__(self) -> None:
        self.seen: list[ChallengeCardContent] = []

    def render(self, content: ChallengeCardContent, card_format: CardFormat) -> bytes:
        self.seen.append(content)
        return super().render(content, card_format)


@pytest.fixture
def spy(monkeypatch: pytest.MonkeyPatch) -> SpyRenderer:
    renderer = SpyRenderer()
    monkeypatch.setattr(web_composition, "ChallengeCardRenderer", lambda: renderer)
    return renderer


@pytest.fixture
async def cards(spy: SpyRenderer, monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[World]:
    async with open_world(monkeypatch) as world:
        world.settings = web_settings(RETROSPECTIVA_ATIVA=True, RETROSPECTIVA_SITE="tehia.exemplo")
        yield world


async def test_routes_do_not_exist_with_the_flag_off(cards: World) -> None:
    cards.settings = web_settings()
    made = await group(cards, "ana")
    ana = made.members[0]
    base = f"/desafios/{made.challenge_id}/cartao"

    assert (await ana.get(base)).status_code == 404
    assert (await ana.get(f"{base}.png?formato=alto")).status_code == 404
    assert (await ana.post(f"{base}/autorizar", {"on": True})).status_code == 404


async def test_deadline_access_and_options(cards: World) -> None:
    made = await group(cards, "ana")
    ana = made.members[0]
    outsider = await cards.person("eva")
    base = f"/desafios/{made.challenge_id}/cartao"

    early = await ana.get(base)
    assert early.json() == {
        "available": False,
        "available_from": AVAILABLE_FROM,
        "text": None,
        "authorized": False,
    }
    refused = await ana.get(f"{base}.png?formato=alto")
    assert (refused.status_code, refused.json()) == (409, {"code": "ainda_nao"})
    for path in (f"{base}.png?formato=largo", f"{base}.png", f"{base}?pontos=2"):
        assert (await ana.get(path)).status_code == 422
    assert (await outsider.get(base)).status_code == 404
    assert (await outsider.get(f"{base}.png?formato=alto")).status_code == 404
    assert (await outsider.post(f"{base}/autorizar", {"on": True})).status_code == 404
    assert (await ana.get("/desafios/nao-e-id/cartao")).status_code == 404
    # Vale antes do fim.
    assert (await ana.post(f"{base}/autorizar", {"on": True})).status_code == 204
    assert (await ana.get(base)).json()["authorized"] is True


async def test_card_never_carries_task_data(cards: World, spy: SpyRenderer) -> None:
    made = await group(cards, "ana", "leo", "rui", "bia")
    ana, leo = made.members[:2]
    base = f"/desafios/{made.challenge_id}/cartao"
    assert (await leo.done(await leo.create_task(MARKER))).status_code == 200
    assert (await ana.done(await ana.create_task(MARKER))).status_code == 200
    day = await ana.post(f"/desafios/{made.challenge_id}/marcar", {"day": TODAY.isoformat()})
    assert day.status_code == 200, day.text
    assert (await leo.post(f"{base}/autorizar", {"on": True})).status_code == 204

    cards.advance(days=8)
    ana.client = await cards.sign_in(ana.email)
    shown = await ana.get(f"{base}?pontos=1&apelido=1")
    image = await ana.get(f"{base}.png?formato=quadrado&pontos=1&apelido=1")

    text = (
        f"Tehia. Leitura · 7 dias. {TODAY:%d/%m} a {TODAY + timedelta(days=6):%d/%m}. "
        f"Juntos somamos 2 dias ativos. Com: {ana.nickname}, {leo.nickname}. "
        "Marquei 1 de 7 dias. tehia.exemplo."
    )
    assert shown.json()["text"] == text
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    assert image.headers["cache-control"] == "no-store"
    assert Image.open(BytesIO(image.content)).size == (1080, 1080)
    (content,) = spy.seen
    # O apelido tem sufixo sorteado, que pode conter "37" por acaso: confere os apelidos
    # por igualdade e procura os marcadores em todo o resto.
    assert content.nicknames == (ana.nickname, leo.nickname)
    drawn = repr(replace(content, nicknames=()))
    written = text.replace(ana.nickname, "").replace(leo.nickname, "")
    for hidden in ("marcador", "07:45", "37", "paginas"):
        assert hidden not in drawn
        assert hidden not in written


async def test_image_carries_the_text_of_what_it_draws(cards: World) -> None:
    made = await group(cards, "ana", "leo")
    ana = made.members[0]
    path = f"/desafios/{made.challenge_id}/cartao"
    cards.advance(days=8)
    ana.client = await cards.sign_in(ana.email)

    image = await ana.get(f"{path}.png?formato=quadrado")

    assert unquote(image.headers["x-card-text"]) == (await ana.get(path)).json()["text"]


async def test_twenty_images_per_account_each_window(cards: World) -> None:
    made = await group(cards, "ana", "leo")
    ana, leo = made.members
    path = f"/desafios/{made.challenge_id}/cartao.png?formato=quadrado"
    cards.advance(days=8)
    shared = cards.client()
    first = await cards.sign_in(ana.email, shared)

    for _ in range(20):
        assert (await first.get(f"/api{path}")).status_code == 200
    assert (await first.get(f"/api{path}")).status_code == 429
    ana.client = first
    cards.advance(minutes=15)
    assert (await ana.get(path)).status_code == 200
    # Outra conta na mesma aplicação tem o próprio limite.
    leo.client = await cards.sign_in(leo.email, shared)
    assert (await leo.get(path)).status_code == 200
