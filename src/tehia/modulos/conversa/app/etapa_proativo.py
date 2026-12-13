"""Etapa proativa: o evento agendado vai direto ao ``iniciar`` do fluxo do evento."""

from dataclasses import dataclass
from typing import ClassVar

from tehia.modulos.conversa.app.etapas import Decisao, _iniciar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import LimparEstado, RegistrarEvento, SalvarEstado, TipoEvento
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import EstadoConversa


def _suprimido(motivo: str, evento: EventoProativo) -> Decisao:
    return Decisao(
        etapa="proativo",
        acoes=[
            RegistrarEvento(
                TipoEvento("proativo.suprimido"),
                {"motivo": motivo, "fluxo": evento.fluxo, "tipo": evento.tipo},
            )
        ],
    )


@dataclass(frozen=True, slots=True)
class EtapaProativo:
    """Trata ``EventoProativo`` sem passar pelas etapas de opção e comando.

    Usuário pausado ou fluxo desconhecido: descarta com ``proativo.suprimido``.
    Se outro fluxo já está ativo, o proativo não mexe no estado dele: descarta
    ``SalvarEstado`` e ``LimparEstado`` e mantém o resto (envio, agendamento).
    """

    nome: ClassVar[str] = "proativo"

    registro: RegistroFluxos

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, EventoProativo):
            return None
        if contexto.usuario.status == "pausado":
            return _suprimido("pausado", entrada)
        fluxo = self.registro.obter(entrada.fluxo)
        if fluxo is None:
            return _suprimido("fluxo_desconhecido", entrada)
        decisao = await _iniciar(fluxo, entrada, contexto, "proativo", entrada.fluxo)
        if estado is None or estado.fluxo == entrada.fluxo:
            return decisao
        return Decisao(
            etapa=decisao.etapa,
            acoes=[a for a in decisao.acoes if not isinstance(a, SalvarEstado | LimparEstado)],
        )
