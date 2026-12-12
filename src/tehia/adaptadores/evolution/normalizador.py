from dataclasses import dataclass

from tehia.shared.portas.canal import (
    Ignorada,
    MensagemRecebida,
    RespostaOpcao,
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


def normalizar(payload: dict[str, object]) -> MensagemRecebida | RespostaOpcao | Ignorada:
    """Normaliza um payload da Evolution para o modelo de domínio."""
    tipo_obj = payload.get("type", "")
    tipo = str(tipo_obj) if tipo_obj is not None else ""
    dados_obj = payload.get("data", {})
    dados = dados_obj if isinstance(dados_obj, dict) else {}
    if tipo == "poll_vote":
        return _normalizar_voto(dados)
    if tipo not in ("text", "audio"):
        return Ignorada(motivo=f"tipo nao suportado: {tipo}")

    remetente_obj = dados.get("remoteJid", "")
    remetente = str(remetente_obj) if remetente_obj is not None else ""
    mensagem_obj = dados.get("message", {})
    mensagem = mensagem_obj if isinstance(mensagem_obj, dict) else {}
    texto_obj = mensagem.get("conversation", "")
    texto = str(texto_obj) if texto_obj is not None else ""
    id_externo_obj = dados.get("id", "")
    id_externo = str(id_externo_obj) if id_externo_obj is not None else ""
    encaminhada = _detectar_encaminhada(dados, mensagem)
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
