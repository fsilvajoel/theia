import hmac
import json
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, Request

from tehia.adaptadores.evolution.normalizador import normalizar
from tehia.shared.portas.canal import Ignorada, MensagemRecebida
from tehia.shared.resultado import Err

router = APIRouter()
NOME_TAREFA = "tehia.adaptadores.procrastinate.tarefas.processar_mensagem"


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

    mensagem = normalizar(payload)
    if isinstance(mensagem, Ignorada):
        return {"recebido": True, "ignorado": True}
    if not isinstance(mensagem, MensagemRecebida) or mensagem.tipo != "texto":
        return {"recebido": True, "ignorado": True}

    mensagens = request.app.state.mensagens
    if not await mensagens.registrar(mensagem):
        return {"recebido": True, "duplicado": True}

    fila = request.app.state.fila
    resultado = await fila.enfileirar(
        NOME_TAREFA,
        {"mensagem_id": mensagem.id_externo},
        queueing_lock=f"evolution:{mensagem.id_externo}",
    )
    if isinstance(resultado, Err):
        if resultado.erro.codigo == "fila.ja_enfileirado":
            return {"recebido": True, "enfileirado": True}
        raise HTTPException(status_code=503, detail="falha ao enfileirar mensagem")

    return {"recebido": True, "enfileirado": True}
