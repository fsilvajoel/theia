from dataclasses import dataclass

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


def normalizar(payload: dict[str, object]) -> MensagemRecebida | RespostaOpcao | Ignorada:
    """Normaliza um payload da Evolution para o modelo de domínio."""
    tipo_obj = payload.get("type", "")
    tipo = str(tipo_obj) if tipo_obj is not None else ""
    if tipo not in ("text", "audio"):
        return Ignorada(motivo=f"tipo nao suportado: {tipo}")

    dados_obj = payload.get("data", {})
    dados = dados_obj if isinstance(dados_obj, dict) else {}
    remetente_obj = dados.get("remoteJid", "")
    remetente = str(remetente_obj) if remetente_obj is not None else ""
    mensagem_obj = dados.get("message", {})
    mensagem = mensagem_obj if isinstance(mensagem_obj, dict) else {}
    texto_obj = mensagem.get("conversation", "")
    texto = str(texto_obj) if texto_obj is not None else ""
    id_externo_obj = dados.get("id", "")
    id_externo = str(id_externo_obj) if id_externo_obj is not None else ""
    encaminhada_obj = dados.get("isForwarded", False)
    encaminhada = bool(encaminhada_obj)
    recebida_em_obj = dados.get("messageTimestamp", "")
    recebida_em = str(recebida_em_obj) if recebida_em_obj is not None else ""

    return MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente=remetente,
        tipo=tipo,
        texto=texto,
        encaminhada=encaminhada,
        recebida_em=recebida_em,
    )
