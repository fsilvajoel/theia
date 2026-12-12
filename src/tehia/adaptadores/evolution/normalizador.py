from dataclasses import dataclass
from datetime import UTC, datetime

from tehia.shared.portas.canal import (
    Ignorada,
    MensagemRecebida,
    RespostaOpcao,
)


@dataclass(frozen=True, slots=True)
class MensagemEvolution:
    tipo: str
    remetente: str
    texto: str
    id_externo: str
    encaminhada: bool
    recebida_em: str


def normalizar(payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada:
    """Normaliza um payload da Evolution para o modelo de domínio."""
    if not isinstance(payload, dict):
        return Ignorada(motivo="payload invalido")

    if "event" in payload:
        return _normalizar_evento_evolution(payload)

    return _normalizar_payload_legado(payload)


def _normalizar_evento_evolution(
    payload: dict[str, object],
) -> MensagemRecebida | Ignorada:
    evento_obj = payload.get("event", "")
    evento = str(evento_obj).replace("_", ".").lower()
    if evento != "messages.upsert":
        return Ignorada(motivo="evento nao suportado")

    dados_obj = payload.get("data", {})
    dados = dados_obj if isinstance(dados_obj, dict) else {}
    chave_obj = dados.get("key", {})
    chave = chave_obj if isinstance(chave_obj, dict) else {}
    if chave.get("fromMe") is True:
        return Ignorada(motivo="mensagem enviada pela instancia")

    remetente = _texto(chave.get("remoteJid"))
    id_externo = _texto(chave.get("id"))
    tipo_mensagem = _texto(dados.get("messageType"))
    mensagem_obj = dados.get("message", {})
    mensagem = mensagem_obj if isinstance(mensagem_obj, dict) else {}

    if tipo_mensagem == "conversation":
        tipo = "text"
        texto = _texto(mensagem.get("conversation"))
    elif tipo_mensagem == "extendedTextMessage":
        tipo = "text"
        texto_obj = mensagem.get("extendedTextMessage", {})
        texto_dados = texto_obj if isinstance(texto_obj, dict) else {}
        texto = _texto(texto_dados.get("text"))
    elif tipo_mensagem == "audioMessage":
        tipo = "audio"
        texto = ""
    else:
        return Ignorada(motivo="tipo nao suportado")

    if not remetente or len(remetente) > 255 or not id_externo or len(id_externo) > 255:
        return Ignorada(motivo="identificadores ausentes ou invalidos")
    if tipo == "text" and (not texto or len(texto) > 4096):
        return Ignorada(motivo="texto vazio ou longo demais")

    timestamp_obj = dados.get("messageTimestamp", "")
    if isinstance(timestamp_obj, int | float):
        try:
            recebida_em = datetime.fromtimestamp(timestamp_obj, UTC).isoformat()
        except (OverflowError, OSError, ValueError):
            return Ignorada(motivo="timestamp invalido")
    else:
        recebida_em = _texto(timestamp_obj)

    texto_dados = mensagem.get("extendedTextMessage", {})
    texto_mensagem = texto_dados if isinstance(texto_dados, dict) else {}
    contexto_obj = texto_mensagem.get("contextInfo", {})
    contexto = contexto_obj if isinstance(contexto_obj, dict) else {}

    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=remetente,
        tipo=tipo,
        texto=texto,
        encaminhada=contexto.get("isForwarded") is True,
        recebida_em=recebida_em,
    )


def _normalizar_payload_legado(
    payload: dict[str, object],
) -> MensagemRecebida | Ignorada:
    tipo_obj = payload.get("type", "")
    tipo = str(tipo_obj) if tipo_obj is not None else ""
    if tipo not in ("text", "audio"):
        return Ignorada(motivo=f"tipo nao suportado: {tipo}")

    dados_obj = payload.get("data", {})
    dados = dados_obj if isinstance(dados_obj, dict) else {}
    remetente = _texto(dados.get("remoteJid"))
    mensagem_obj = dados.get("message", {})
    mensagem = mensagem_obj if isinstance(mensagem_obj, dict) else {}
    texto = _texto(mensagem.get("conversation"))
    id_externo = _texto(dados.get("id"))
    encaminhada = dados.get("isForwarded") is True
    recebida_em = _texto(dados.get("messageTimestamp"))

    if not remetente or len(remetente) > 255 or not id_externo or len(id_externo) > 255:
        return Ignorada(motivo="identificadores ausentes ou invalidos")
    if tipo == "text" and (not texto or len(texto) > 4096):
        return Ignorada(motivo="texto vazio ou longo demais")

    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=remetente,
        tipo=tipo,
        texto=texto,
        encaminhada=encaminhada,
        recebida_em=recebida_em,
    )


def _texto(valor: object) -> str:
    return valor if isinstance(valor, str) else ""
