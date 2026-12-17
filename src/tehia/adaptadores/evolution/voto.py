"""Leitura do voto de enquete no evento ``messages.upsert`` da Evolution.

Formato tirado do código-fonte da Evolution API 2.3.8, ainda não conferido com um voto
real (tarefa 2.1): ``messageType`` é ``pollUpdateMessage`` e a própria Evolution
decifra o voto, deixando em ``message.pollUpdateMessage.vote.selectedOptions`` os nomes
das opções marcadas. Lista vazia é voto retirado ou que a Evolution não decifrou.
Todo o parsing do formato fica aqui.
"""

TIPO_MENSAGEM_VOTO = "pollUpdateMessage"

_MAX_ROTULO = 256


def opcao_votada(mensagem: dict[str, object]) -> str | None:
    """Rótulo da única opção marcada; ``None`` se não houver exatamente uma legível."""
    atualizacao = mensagem.get(TIPO_MENSAGEM_VOTO)
    voto = atualizacao.get("vote") if isinstance(atualizacao, dict) else None
    escolhidas = voto.get("selectedOptions") if isinstance(voto, dict) else None
    if not isinstance(escolhidas, list) or len(escolhidas) != 1:
        return None
    rotulo = escolhidas[0]
    if not isinstance(rotulo, str) or not rotulo.strip() or len(rotulo) > _MAX_ROTULO:
        return None
    return rotulo
