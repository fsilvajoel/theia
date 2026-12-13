"""Roteador mínimo da conversa: roda as etapas em ordem e registra a decisão."""

from collections.abc import Sequence

from tehia.modulos.conversa.app.etapas import (
    ConfiguracaoPort,
    Decisao,
    Etapa,
    EtapaCadastro,
    EtapaFluxoAtivo,
    EtapaPadrao,
)
from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.portas.crise import DetectorCrisePort


class Roteador:
    """Escolhe a primeira etapa que decide e sempre registra ``rota.decidida``."""

    def __init__(
        self,
        fluxos: RegistroFluxos,
        config: ConfiguracaoPort,
        etapas: Sequence[Etapa] | None = None,
        detector_crise: DetectorCrisePort | None = None,
    ) -> None:
        self.fluxos = fluxos
        self.config = config
        self.etapas: tuple[Etapa, ...] = (
            tuple(etapas)
            if etapas is not None
            else (
                *((EtapaCrise(detector_crise),) if detector_crise is not None else ()),
                EtapaFluxoAtivo(fluxos),
                EtapaCadastro(fluxos, config),
                EtapaPadrao(fluxos, config),
            )
        )

    async def handle(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> list[Acao]:
        decisao: Decisao | None = None
        for etapa in self.etapas:
            try:
                decisao = await etapa.aplicar(entrada, estado, contexto)
            except Exception:
                decisao = Decisao(
                    etapa=etapa.nome,
                    acoes=[
                        EnviarTexto(ChaveTexto("geral.erro_generico")),
                        LimparEstado(),
                        RegistrarEvento(TipoEvento("fluxo.erro"), {"fluxo": "desconhecido"}),
                    ],
                )
                break
            if decisao is not None:
                break
        if decisao is None:
            decisao = Decisao(etapa="padrao", acoes=[])
        return [
            *decisao.acoes,
            RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": decisao.etapa}),
        ]
