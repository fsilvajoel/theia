from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Final

from tehia.shared.conversa.contexto import StatusUsuario
from tehia.shared.ids import UsuarioId

# Check-in de quem não escolheu horário (pulou no cadastro ou ligou o número pela web).
DEFAULT_CHECKIN_TIME: Final = time(8, 0)


@dataclass(frozen=True, slots=True)
class Usuario:
    """Usuário identificado num canal.

    O telefone é dado pessoal: fica só em memória e nunca vai para
    log, evento nem repr.
    """

    id: UsuarioId
    canal: str
    telefone: str | None = field(repr=False)  # nulo em conta só da web
    nome: str | None
    fuso: str
    horario_checkin: time | None
    status: StatusUsuario
    consentiu_em: datetime | None
    criado_em: datetime
    termo_versao: str | None = None
