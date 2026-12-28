"""Pedidos das salas, usados pelos testes de integração."""

from httpx import Response

from tests.integracao.web.support import Person


async def enter_room(person: Person, challenge_id: str, mode: str = "neutro") -> Response:
    response = await person.post(f"/desafios/{challenge_id}/sala/entrar", {"mode": mode})
    assert response.status_code == 200, response.text
    return response


async def answer_room(person: Person, session_id: str, answer: str) -> Response:
    return await person.post(f"/salas/{session_id}/resposta", {"answer": answer})


async def show_room(person: Person, challenge_id: str) -> Response:
    response = await person.get(f"/desafios/{challenge_id}/sala")
    assert response.status_code == 200, response.text
    return response
