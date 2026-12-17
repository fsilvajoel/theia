"""Reconhece o pedido para a Tehia mandar a mensagem no lugar da pessoa."""

import re
from typing import Final

_SEND_FOR_ME: Final = re.compile(r"(manda|mande|envia|envie) (voc[eê]|vc) (para|pra|pro|ao|à|a) .+")


def is_send_for_me(text: str) -> bool:
    """Ex.: "manda você para o João". Só vale a mensagem inteira."""
    return _SEND_FOR_ME.fullmatch(" ".join(text.casefold().split())) is not None
