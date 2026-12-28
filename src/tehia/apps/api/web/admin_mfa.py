"""Segundo fator (TOTP, RFC 6238) e o cookie da sessão administrativa curta."""

import hmac
import struct
from datetime import datetime, timedelta
from typing import Final

PASSO_SEGUNDOS: Final = 30
DIGITOS: Final = 6
TOLERANCIA_PASSOS: Final = 1
DURACAO_ADMIN: Final = timedelta(minutes=15)
"""Prazo fixo, sem renovação: vencido, pede outro código."""


def codigo_totp(chave: bytes, contador: int) -> str:
    resumo = hmac.digest(chave, struct.pack(">Q", contador), "sha1")
    inicio = resumo[-1] & 0x0F
    numero = int.from_bytes(resumo[inicio : inicio + 4], "big") & 0x7FFFFFFF
    return str(numero % 10**DIGITOS).zfill(DIGITOS)


def conferir_totp(chave: bytes, digitado: str, agora: datetime, usado: int) -> int | None:
    """Contador do código aceito; ``None`` se errado, fora do prazo ou já usado."""
    limpo = "".join(digitado.split())
    if len(limpo) != DIGITOS or not (limpo.isascii() and limpo.isdecimal()):
        return None
    atual = int(agora.timestamp()) // PASSO_SEGUNDOS
    aceito: int | None = None
    # Sem parar no primeiro acerto: o tempo não diz qual janela conferiu.
    for contador in range(atual - TOLERANCIA_PASSOS, atual + TOLERANCIA_PASSOS + 1):
        if hmac.compare_digest(codigo_totp(chave, contador), limpo) and contador > usado:
            aceito = contador
    return aceito


def _assinatura(segredo_web: str, chave_totp: bytes, sessao: str, vence: int) -> str:
    # Preso à sessão da web (sair derruba) e ao segredo TOTP (trocar revoga).
    chave = hmac.digest(segredo_web.encode(), b"admin-v1|" + chave_totp, "sha256")
    return hmac.new(chave, f"{vence}|{sessao}".encode(), "sha256").hexdigest()


def emitir_cookie(segredo_web: str, chave_totp: bytes, sessao: str, agora: datetime) -> str:
    vence = int((agora + DURACAO_ADMIN).timestamp())
    return f"{vence}.{_assinatura(segredo_web, chave_totp, sessao, vence)}"


def cookie_valido(
    segredo_web: str, chave_totp: bytes, sessao: str, valor: str, agora: datetime
) -> bool:
    prazo, _, assinatura = valor.partition(".")
    if not (prazo.isascii() and prazo.isdecimal()) or len(prazo) > 12:
        return False
    vence = int(prazo)
    if vence <= agora.timestamp():
        return False
    esperada = _assinatura(segredo_web, chave_totp, sessao, vence)
    return hmac.compare_digest(esperada.encode(), assinatura.encode())
