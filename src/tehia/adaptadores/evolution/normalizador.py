from dataclasses import dataclass
from datetime import UTC, datetime

from tehia.shared.portas.canal import (
    TIPO_MIDIA,
    Ignorada,
    MensagemRecebida,
    RespostaOpcao,
)

from .voto import TIPO_MENSAGEM_VOTO, opcao_votada

# Sem texto para ler: a pessoa recebe um aviso. Reação e afins seguem ignorados.
_TIPOS_DE_MIDIA = frozenset(
    {
        "imageMessage",
        "videoMessage",
        "stickerMessage",
        "documentMessage",
        "documentWithCaptionMessage",
        "locationMessage",
        "contactMessage",
    }
)


def _pontuacao_encaminha(contexto_obj: object) -> bool:
    if not isinstance(contexto_obj, dict):
        return False
    pontuacao = contexto_obj.get("forwardingScore")
    return isinstance(pontuacao, int) and not isinstance(pontuacao, bool) and pontuacao > 0


def _detectar_encaminhada(dados: dict[str, object], mensagem: dict[str, object]) -> bool:
    if dados.get("isForwarded") is True:
        return True
    if _pontuacao_encaminha(dados.get("contextInfo")):
        return True
    estendida_obj = mensagem.get("extendedTextMessage")
    if isinstance(estendida_obj, dict) and _pontuacao_encaminha(estendida_obj.get("contextInfo")):
        return True
    return False


@dataclass(frozen=True, slots=True)
class MensagemEvolution:
    tipo: str
    remetente: str
    texto: str
    id_externo: str
    encaminhada: bool
    recebida_em: str


def _normalizar_voto(dados: dict[str, object]) -> RespostaOpcao | Ignorada:
    atualizacoes = dados.get("pollUpdates")
    if not isinstance(atualizacoes, list) or len(atualizacoes) != 1:
        return Ignorada(motivo="voto sem atualizacao unica")
    atualizacao = atualizacoes[0]
    voto = atualizacao.get("vote") if isinstance(atualizacao, dict) else None
    escolhidas = voto.get("selectedOptions") if isinstance(voto, dict) else None
    if not isinstance(escolhidas, list) or not escolhidas:
        return Ignorada(motivo="voto retirado")
    if len(escolhidas) != 1:
        return Ignorada(motivo="voto trocado")
    opcao = escolhidas[0]
    indice = opcao.get("index") if isinstance(opcao, dict) else None
    if not isinstance(indice, int) or isinstance(indice, bool) or indice < 1:
        return Ignorada(motivo="voto com indice invalido")
    return RespostaOpcao(opcao_id=str(indice), texto="")


def normalizar(payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada:
    """Normaliza um payload da Evolution para o modelo de domínio."""
    if not isinstance(payload, dict):
        return Ignorada(motivo="payload invalido")

    if "event" in payload:
        return _normalizar_evento_evolution(payload)

    return _normalizar_payload_legado(payload)


def _normalizar_evento_evolution(
    payload: dict[str, object],
) -> MensagemRecebida | RespostaOpcao | Ignorada:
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

    if tipo_mensagem == TIPO_MENSAGEM_VOTO:
        if remetente.endswith("@g.us"):
            return Ignorada(motivo="conversas em grupo nao suportadas")
        rotulo = opcao_votada(mensagem)
        if rotulo is None:
            return Ignorada(motivo="voto sem opcao unica legivel")
        return RespostaOpcao(opcao_id=rotulo, texto="")

    if tipo_mensagem == "conversation":
        tipo = "text"
        texto = _texto(mensagem.get("conversation"))
    elif tipo_mensagem == "extendedTextMessage":
        tipo = "text"
        texto_obj = mensagem.get("extendedTextMessage", {})
        texto_dados = texto_obj if isinstance(texto_obj, dict) else {}
        texto = _texto(texto_dados.get("text"))
    elif tipo_mensagem == "audioMessage":
        audio_obj = mensagem.get("audioMessage")
        if not isinstance(audio_obj, dict):
            return Ignorada(motivo="conteudo de audio invalido")
        tipo = "audio"
        texto = ""
    elif tipo_mensagem in _TIPOS_DE_MIDIA:
        tipo = TIPO_MIDIA
        texto = ""
    else:
        return Ignorada(motivo="tipo nao suportado")

    if not remetente or len(remetente) > 255 or not id_externo or len(id_externo) > 255:
        return Ignorada(motivo="identificadores ausentes ou invalidos")
    if remetente.endswith("@g.us"):
        return Ignorada(motivo="conversas em grupo nao suportadas")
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

    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=remetente,
        tipo=_tipo_dominio(tipo),
        texto=texto,
        encaminhada=_detectar_encaminhada(dados, mensagem),
        recebida_em=recebida_em,
    )


def _normalizar_payload_legado(
    payload: dict[str, object],
) -> MensagemRecebida | RespostaOpcao | Ignorada:
    tipo_obj = payload.get("type", "")
    tipo = str(tipo_obj) if tipo_obj is not None else ""
    dados_obj = payload.get("data", {})
    dados = dados_obj if isinstance(dados_obj, dict) else {}
    if tipo == "poll_vote":
        return _normalizar_voto(dados)
    if tipo not in ("text", "audio"):
        return Ignorada(motivo=f"tipo nao suportado: {tipo}")

    remetente = _texto(dados.get("remoteJid"))
    mensagem_obj = dados.get("message", {})
    mensagem = mensagem_obj if isinstance(mensagem_obj, dict) else {}
    texto = _texto(mensagem.get("conversation"))
    id_externo = _texto(dados.get("id"))
    encaminhada = _detectar_encaminhada(dados, mensagem)
    recebida_em_obj = dados.get("messageTimestamp")
    recebida_em = (
        str(recebida_em_obj)
        if isinstance(recebida_em_obj, int) and not isinstance(recebida_em_obj, bool)
        else _texto(recebida_em_obj)
    )

    if not remetente or len(remetente) > 255 or not id_externo or len(id_externo) > 255:
        return Ignorada(motivo="identificadores ausentes ou invalidos")
    if remetente.endswith("@g.us"):
        return Ignorada(motivo="conversas em grupo nao suportadas")
    if tipo == "text" and (not texto or len(texto) > 4096):
        return Ignorada(motivo="texto vazio ou longo demais")
    if tipo == "audio" and not isinstance(mensagem.get("audioMessage"), dict):
        return Ignorada(motivo="conteudo de audio invalido")

    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=remetente,
        tipo=_tipo_dominio(tipo),
        texto=texto,
        encaminhada=encaminhada,
        recebida_em=recebida_em,
    )


def _tipo_dominio(tipo: str) -> str:
    """O canal fala "text"; o domínio (``MensagemRecebida.tipo``) usa "texto" | "audio"."""
    return "texto" if tipo == "text" else tipo


def _texto(valor: object) -> str:
    return valor if isinstance(valor, str) else ""


def origem_voto(payload: object) -> tuple[str, str] | None:
    """Remetente e id do voto de enquete (``remoteJid``, ``id``), para a fila e a dedupe.

    O ``RespostaOpcao`` do domínio não leva o remetente; o webhook usa este par
    para identificar quem votou. ``None`` se faltar algum dos dois.
    """
    if not isinstance(payload, dict):
        return None
    dados_obj = payload.get("data", {})
    dados = dados_obj if isinstance(dados_obj, dict) else {}
    if "event" in payload:
        # No evento real os identificadores ficam em ``data.key``.
        chave_obj = dados.get("key")
        origem = chave_obj if isinstance(chave_obj, dict) else {}
    elif payload.get("type") == "poll_vote":
        origem = dados
    else:
        return None
    remetente = _texto(origem.get("remoteJid"))
    id_externo = _texto(origem.get("id"))
    if not remetente or len(remetente) > 255 or not id_externo or len(id_externo) > 255:
        return None
    return remetente, id_externo
