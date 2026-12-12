"""Composição do worker: monta o motor de conversa a partir das portas injetadas."""

from dataclasses import dataclass

from procrastinate import App

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.adaptadores.procrastinate.app import criar_app
from tehia.modulos._referencia.fluxo_exemplo.fluxo import CriarNota, FluxoNotaRapida
from tehia.modulos.comandos.fluxos.ajuda import FluxoAjuda
from tehia.modulos.comandos.fluxos.apagar import ApagarDadosUsuario, FluxoApagar
from tehia.modulos.comandos.fluxos.pausar import FluxoPausar
from tehia.modulos.comandos.fluxos.voltar import FluxoVoltar
from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO, EtapaComando
from tehia.modulos.conversa.app.etapa_ia import EtapaIA
from tehia.modulos.conversa.app.etapa_opcao import EtapaOpcao
from tehia.modulos.conversa.app.etapa_proativo import EtapaProativo
from tehia.modulos.conversa.app.etapa_regra import EtapaRegra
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
from tehia.modulos.usuarios.fluxos.onboarding import ConcluirOnboarding, FluxoOnboarding
from tehia.settings import Settings
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.crise import DetectorCrisePort, SinalCrise
from tehia.shared.portas.eventos import EventosPort
from tehia.shared.portas.fila import FilaPort
from tehia.shared.portas.ia import IAPort
from tehia.shared.portas.identidade import IdentidadePort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.mensagens import MensagensRecebidasPort
from tehia.shared.portas.pausa import PausaPort
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.portas.transcricao import TranscricaoPort

from .processador import (
    ConsumidorMensagens,
    EntregaMotor,
    ProcessadorEco,
    ProcessadorMensagem,
)
from .processador import ProcessadorEntrada as EntradaConsumidor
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
    ia: IAPort
    concluir_onboarding: ConcluirOnboarding
    apagar_dados: ApagarDadosUsuario


class _DetectorCriseAdaptado:
    """Converte o sinal do detector do domínio de crise no sinal da porta."""

    def __init__(self, detector: DetectorCrise) -> None:
        self._detector = detector

    def detectar(self, texto: str) -> SinalCrise | None:
        sinal = self._detector.detectar(texto)
        if sinal is None:
            return None
        return SinalCrise(termo_id=sinal.termo_id, versao_lista=sinal.versao_lista)


def montar_roteador(portas: Portas, detector: DetectorCrisePort | None = None) -> Roteador:
    """Monta o roteador com o registro de fluxos e as etapas na ordem final.

    Ordem: crise, opção, comando, fluxo ativo, cadastro, regra, ia (atrás da
    flag ``roteamento_ia_ativo``) e padrão.
    """
    fluxos = RegistroFluxos(
        [
            FluxoOnboarding(portas.concluir_onboarding),
            FluxoPausar(),
            FluxoVoltar(),
            FluxoApagar(portas.apagar_dados),
            FluxoAjuda(),
            FluxoNotaRapida(portas.criar_nota),
        ],
        comandos=COMANDOS_PADRAO,
    )
    return Roteador(
        fluxos,
        portas.config,
        etapas=[
            EtapaCrise(detector or _DetectorCriseAdaptado(DetectorCrise.padrao())),
            EtapaProativo(fluxos),
            EtapaOpcao(fluxos, portas.perguntas),
            EtapaComando(fluxos),
            EtapaFluxoAtivo(fluxos),
            EtapaCadastro(fluxos, portas.config),
            EtapaRegra(fluxos),
            EtapaIA(fluxos, portas.config, portas.ia),
            EtapaPadrao(fluxos, portas.config),
        ],
    )


def montar_processador(
    portas: Portas, detector: DetectorCrisePort | None = None
) -> ProcessadorIdempotente:
    """Monta ``ProcessarEntrada`` sobre o roteador de ``montar_roteador``."""
    roteador = montar_roteador(portas, detector)
    etapa_crise = roteador.etapas[0]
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
    *,
    mensagens: MensagensRecebidasPort | None = None,
    canal: CanalPort | None = None,
    consumidor: ProcessadorMensagem | None = None,
) -> App:
    """Cria o app do worker.

    A tarefa do webhook (``mensagem_id`` deduplicado em ``mensagens_pendentes``)
    sempre é registrada. Com o motor montado (``processador`` e ``baixador``),
    ela entrega a mensagem ao motor e as tarefas do motor também são
    registradas; sem eles, segue o caminho atual: o eco controlado.
    """
    if consumidor is None:
        repositorio: MensagensRecebidasPort = (
            mensagens
            if mensagens is not None
            else MensagensRecebidasRepositorio(criar_engine(settings))
        )
        entrada: EntradaConsumidor
        if processador is not None and baixador is not None:
            entrada = EntregaMotor(processador, baixador)
        else:
            entrada = ProcessadorEco(
                canal=canal if canal is not None else EvolutionCliente(settings),
                eco_ativo=settings.ECO_ATIVO,
                destino_teste=settings.ECO_DESTINO_TESTE,
            )
        consumidor = ConsumidorMensagens(repositorio, entrada)
    app = criar_app(settings, consumidor)
    if processador is not None and baixador is not None:
        registrar_tarefas(app, processador, baixador)
        registrar_tarefa_proativa(app, processador, relogio)
    return app
