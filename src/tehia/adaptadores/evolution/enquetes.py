from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Protocol

import httpx

from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.resultado import Err, Ok, Resultado


class ProtocoloClienteEvolution(Protocol):
    async def enviar_enquete(
        self, numero: str, titulo: str, opcoes: Sequence[str]
    ) -> httpx.Response: ...

    async def enviar_mensagem(self, numero: str, texto: str) -> httpx.Response: ...


def texto_numerado(texto: str, opcoes: Sequence[str]) -> str:
    linhas = [texto, *(f"{indice} {opcao}" for indice, opcao in enumerate(opcoes, start=1))]
    return "\n".join(linhas)


def _extrair_id_externo(resposta: httpx.Response) -> str | None:
    try:
        dados = resposta.json()
    except ValueError:
        return None
    if not isinstance(dados, dict):
        return None
    chave = dados.get("key")
    if not isinstance(chave, dict):
        return None
    id_obj = chave.get("id")
    return id_obj if isinstance(id_obj, str) and id_obj else None


def _recibo_ou_erro(destino: str, resposta: httpx.Response) -> Resultado[ReciboEnvio, ErroCanal]:
    id_externo = _extrair_id_externo(resposta)
    if id_externo is None:
        return Err(
            ErroCanal(
                codigo="resposta_invalida",
                mensagem="A Evolution aceitou o envio, mas não devolveu o id da mensagem.",
            )
        )
    return Ok(_recibo(destino, id_externo))


def _recibo(destino: str, id_externo: str) -> ReciboEnvio:
    return ReciboEnvio(
        id_externo=id_externo,
        destino=destino,
        enviado_em=datetime.now(tz=UTC).isoformat(),
    )


async def perguntar_evolution(
    cliente: ProtocoloClienteEvolution,
    destino: str,
    pergunta_id: str,
    texto: str,
    opcoes: Sequence[str],
    enquete_ativa: bool,
) -> Resultado[ReciboEnvio, ErroCanal]:
    _ = pergunta_id
    if not 2 <= len(opcoes) <= 4:
        return Err(
            ErroCanal(
                codigo="opcoes_invalidas",
                mensagem="A pergunta precisa de 2 a 4 opções.",
            )
        )
    if enquete_ativa:
        resposta = await cliente.enviar_enquete(destino, texto, opcoes)
        if resposta.status_code < 400:
            return _recibo_ou_erro(destino, resposta)
    resposta_texto = await cliente.enviar_mensagem(destino, texto_numerado(texto, opcoes))
    if resposta_texto.status_code >= 400:
        return Err(
            ErroCanal(
                codigo="envio_falhou",
                mensagem="A Evolution recusou o envio da pergunta.",
            )
        )
    return _recibo_ou_erro(destino, resposta_texto)
