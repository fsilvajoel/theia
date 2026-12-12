from procrastinate import App

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.evolution.cliente import EvolutionCliente
from tehia.adaptadores.procrastinate.app import criar_app
from tehia.apps.worker.processador import ConsumidorMensagens, ProcessadorEco, ProcessadorMensagem
from tehia.settings import Settings
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.mensagens import MensagensRecebidasPort


def criar_worker(
    settings: Settings,
    mensagens: MensagensRecebidasPort | None = None,
    canal: CanalPort | None = None,
    processador: ProcessadorMensagem | None = None,
) -> App:
    if processador is None:
        if mensagens is None:
            engine = criar_engine(settings)
            repositorio: MensagensRecebidasPort = MensagensRecebidasRepositorio(engine)
        else:
            repositorio = mensagens
        canal_saida = canal if canal is not None else EvolutionCliente(settings)
        entrada = ProcessadorEco(
            canal=canal_saida,
            eco_ativo=settings.ECO_ATIVO,
            destino_teste=settings.ECO_DESTINO_TESTE,
        )
        processador = ConsumidorMensagens(repositorio, entrada)
    return criar_app(settings, processador)
