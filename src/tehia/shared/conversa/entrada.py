from dataclasses import dataclass
from datetime import datetime

from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao


@dataclass(frozen=True, slots=True)
class EventoProativo:
    id_evento: str
    usuario_id: UsuarioId
    fluxo: str
    tipo: str
    dados: DadosEstado
    disparado_em: datetime


Entrada = MensagemRecebida | RespostaOpcao | EventoProativo
