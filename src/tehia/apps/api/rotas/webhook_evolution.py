import hmac
import json
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request

from tehia.adaptadores.evolution.normalizador import normalizar, origem_voto
from tehia.shared.portas.canal import TIPO_MIDIA, Ignorada, MensagemRecebida, RespostaOpcao
from tehia.shared.portas.fila import (
    TAREFA_MENSAGEM_RECEBIDA,
    chave_lock_conversa,
    chave_unica_mensagem,
)
from tehia.shared.portas.mensagens import TIPO_VOTO
from tehia.shared.resultado import Err

router = APIRouter()


@router.post("/evolution")
async def webhook_evolution(
    request: Request,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> dict[str, bool]:
    settings = request.app.state.settings
    chave_esperada = settings.WEBHOOK_APIKEY.get_secret_value()
    if x_api_key is None or not hmac.compare_digest(x_api_key, chave_esperada):
        raise HTTPException(status_code=401, detail="nao autorizado")

    try:
        payload = await request.json()
    except (json.JSONDecodeError, UnicodeDecodeError) as erro:
        raise HTTPException(status_code=400, detail="json invalido") from erro

    mensagem = _entrada(payload)
    if mensagem is None:
        return {"recebido": True, "ignorado": True}

    mensagens = request.app.state.mensagens
    if not await mensagens.registrar(mensagem):
        return {"recebido": True, "duplicado": True}

    fila = request.app.state.fila
    resultado = await fila.enfileirar(
        TAREFA_MENSAGEM_RECEBIDA,
        {"mensagem_id": mensagem.id_externo},
        queueing_lock=chave_unica_mensagem(mensagem.canal, mensagem.id_externo),
        lock=chave_lock_conversa(mensagem.canal, mensagem.remetente),
    )
    if isinstance(resultado, Err):
        if resultado.erro.codigo == "fila.ja_enfileirado":
            return {"recebido": True, "enfileirado": True}
        raise HTTPException(status_code=503, detail="falha ao enfileirar mensagem")

    return {"recebido": True, "enfileirado": True}


def _entrada(payload: object) -> MensagemRecebida | None:
    """Texto, áudio (baixado só no worker), foto e afins (só para o aviso) ou voto de enquete."""
    normalizada = normalizar(payload)
    if isinstance(normalizada, Ignorada):
        return None
    if isinstance(normalizada, RespostaOpcao):
        origem = origem_voto(payload)
        if origem is None:
            return None
        remetente, id_externo = origem
        return MensagemRecebida(
            canal="evolution",
            id_externo=id_externo,
            remetente=remetente,
            tipo=TIPO_VOTO,
            texto=normalizada.opcao_id,
            encaminhada=False,
            recebida_em="",
        )
    if normalizada.tipo not in ("texto", "audio", TIPO_MIDIA):
        return None
    return normalizada
