"""Etapa 0 do roteador: protocolo de crise fixo, sem IA e sem flag."""

from dataclasses import dataclass
from typing import ClassVar

from tehia.modulos.conversa.app.etapas import Decisao
from tehia.shared.conversa.acoes import (
    Acao,
    AlertarOperador,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Pausar,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.crise import DetectorCrisePort


@dataclass(frozen=True, slots=True)
class EtapaCrise:
    """Se o texto casar um termo de crise, limpa o estado, pausa e alerta.

    O evento leva só o id do termo e a versão da lista, nunca o texto.
    """

    nome: ClassVar[str] = "crise"

    detector: DetectorCrisePort

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida) or not entrada.texto:
            return None
        sinal = self.detector.detectar(entrada.texto)
        if sinal is None:
            return None
        # Usuários sem consentimento concluído não são pausados.
        actions: list[Acao] = [LimparEstado()]
        if contexto.usuario.status not in ("novo", "em_cadastro"):
            actions.append(Pausar("crise"))
        actions.extend(
            [
                EnviarTexto(ChaveTexto("crise.resposta_fixa")),
                AlertarOperador("crise"),
                RegistrarEvento(
                    TipoEvento("crise.detectada"),
                    {"termo_id": sinal.termo_id, "versao": sinal.versao_lista},
                ),
            ]
        )
        return Decisao(
            etapa="crise",
            acoes=actions,
        )
