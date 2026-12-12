"""Composição do worker: monta o motor de conversa a partir das portas injetadas."""

from dataclasses import dataclass

from procrastinate import App

from tehia.modulos._referencia.fluxo_exemplo.fluxo import CriarNota, FluxoNotaRapida
from tehia.modulos.conversa.app.etapa_proativo import EtapaProativo
from tehia.modulos.conversa.app.etapas import EtapaCadastro, EtapaFluxoAtivo, EtapaPadrao
from tehia.modulos.conversa.app.executor import ExecutorTransacional
from tehia.modulos.conversa.app.guarda_crise import EtapaCrise
from tehia.modulos.conversa.app.processar_entrada import ProcessarEntrada, UnidadeTrabalhoPort
from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.crise.deteccao.dominio.detector import DetectorCrise
from tehia.settings import Settings
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise
from tehia.shared.portas.eventos import EventosPort
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.identidade import IdentidadePort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.pausa import PausaPort
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.transcricao import TranscricaoPort

from .app import criar_app
from .tarefas import (
    BaixadorAudio,
    EfeitosLembrados,
    ProcessadorEntrada,
    ProcessadorIdempotente,
    registrar_tarefa_proativa,
    registrar_tarefas,
)


@dataclass(frozen=True, slots=True)
class Portas:
    """Tudo o que o motor precisa de fora; os adaptadores reais entram aqui."""

    identidade: IdentidadePort
    transcricao: TranscricaoPort
    repositorio_estado: RepositorioEstado
    eventos: EventosPort
    pausa: PausaPort
    perguntas: PerguntasPort
    canal: CanalPort
    fila: FilaPort
    registro: RegistroExecucao
    unidade_trabalho: UnidadeTrabalhoPort
    relogio: RelogioPort
    config: LeituraConfiguracaoPort
    textos: Textos
    criar_nota: CriarNota


class _DetectorCriseAdaptado:
    """Converte o sinal do detector do domínio de crise no sinal da porta."""

    def __init__(self, detector: DetectorCrise) -> None:
        self._detector = detector

    def detectar(self, texto: str) -> SinalCrise | None:
        sinal = self._detector.detectar(texto)
        if sinal is None:
            return None
        return SinalCrise(termo_id=sinal.termo_id, versao_lista=sinal.versao_lista)


def montar_processador(
    portas: Portas, detector: DetectorCrisePort | None = None
) -> ProcessadorIdempotente:
    """Monta ``ProcessarEntrada`` com a ordem de etapas e o registro de fluxos.

    Etapas hoje: crise (0), fluxo ativo, cadastro e padrão. Opção, comando,
    regra e IA (flag) entram em card seguinte, na ordem: crise, opção,
    comando, fluxo ativo, cadastro, regra, ia, padrão.
    """
    fluxos = RegistroFluxos([FluxoNotaRapida(portas.criar_nota)])
    etapa_crise = EtapaCrise(detector or _DetectorCriseAdaptado(DetectorCrise.padrao()))
    roteador = Roteador(
        fluxos,
        portas.config,
        etapas=[
            etapa_crise,
            EtapaProativo(fluxos),
            EtapaFluxoAtivo(fluxos),
            EtapaCadastro(fluxos, portas.config),
            EtapaPadrao(fluxos, portas.config),
        ],
    )
    efeitos = EfeitosLembrados(
        portas.canal, portas.fila, portas.textos, portas.registro, portas.config
    )
    motor = ProcessarEntrada(
        identidade=portas.identidade,
        transcricao=portas.transcricao,
        repositorio_estado=portas.repositorio_estado,
        roteador=roteador,
        etapa_crise=etapa_crise,
        transacional=ExecutorTransacional(
            portas.repositorio_estado,
            portas.eventos,
            portas.pausa,
            portas.perguntas,
            portas.textos,
        ),
        efeitos=efeitos,
        unidade_trabalho=portas.unidade_trabalho,
        relogio=portas.relogio,
        config=portas.config,
    )
    return ProcessadorIdempotente(
        motor, efeitos, portas.registro, portas.relogio, portas.unidade_trabalho
    )


def criar_worker(
    settings: Settings,
    processador: ProcessadorEntrada | None = None,
    baixador: BaixadorAudio | None = None,
    relogio: RelogioPort | None = None,
) -> App:
    """Cria o app do worker; as tarefas só são registradas com o motor montado."""
    app = criar_app(settings)
    if processador is not None and baixador is not None:
        registrar_tarefas(app, processador, baixador)
        registrar_tarefa_proativa(app, processador, relogio)
    return app
