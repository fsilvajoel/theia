"""Pergunta da bateria do dia logo depois do check-in (desligada sem a flag)."""

from dataclasses import dataclass
from datetime import UTC, date, datetime

from procrastinate import App
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from tehia.adaptadores.banco.eventos import EventosSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.perguntas.pergunta.infra.repositorio import PerguntasSQL
from tehia.modulos.pontuacao.casos_de_uso.bateria import (
    ApagarBateriaEncerradaCasoDeUso,
    BateriaCasoDeUso,
    PerguntaDoCheckin,
)
from tehia.modulos.pontuacao.fluxos.bateria import pergunta_bateria, pergunta_consentimento
from tehia.modulos.pontuacao.infra.repositorio import (
    RepositorioBateriaSqlAlchemy,
    RepositorioDiasSqlAlchemy,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .fechamento import _texto

NOME_TAREFA_APAGAR_BATERIA = "tehia.apps.worker.bateria.apagar_encerrada"
# De hora em hora: apaga logo após a virada UTC e de novo se uma rodada falhar.
CRON_APAGAR_BATERIA = "15 * * * *"


def montar_bateria(sessao: AsyncSession) -> BateriaCasoDeUso:
    return BateriaCasoDeUso(RepositorioBateriaSqlAlchemy(sessao), RepositorioDiasSqlAlchemy(sessao))


@dataclass(frozen=True, slots=True)
class PerguntaBateria:
    bateria: BateriaCasoDeUso
    perguntas: PerguntasPort
    canal: CanalPort
    textos: Textos
    config: LeituraConfiguracaoPort

    async def perguntar(
        self, usuario_id: UsuarioId, destino: str, fuso: str, agora: datetime
    ) -> None:
        """Envia e só então registra: pergunta que não chegou não pode capturar um "1".

        O commit é de quem chamou (o registro da pergunta já faz o dele).
        """
        tipo = await self.bateria.pergunta_do_checkin(
            usuario_id,
            date.fromisoformat(dia_local(agora, fuso)),
            self.config.get("bateria_ativa") == "true",
            self.config.get("bateria_encerramento"),
            agora,
        )
        if tipo is PerguntaDoCheckin.NENHUMA:
            return
        pergunta = (
            pergunta_consentimento(agora, fuso)
            if tipo is PerguntaDoCheckin.CONSENTIMENTO
            else pergunta_bateria(agora, fuso)
        )
        opcoes = tuple(_texto(self.textos, opcao) for opcao in pergunta.opcoes)
        envio = await self.canal.perguntar(
            destino, str(pergunta.pergunta_id), _texto(self.textos, pergunta.chave), opcoes
        )
        if isinstance(envio, Err):
            raise RuntimeError(envio.erro.codigo)
        await self.perguntas.registrar(usuario_id, pergunta, opcoes, agora)


class PerguntaBateriaSQL(PerguntaBateria):
    def __init__(
        self,
        sessao: AsyncSession,
        canal: CanalPort,
        textos: Textos,
        config: LeituraConfiguracaoPort,
        perguntas: PerguntasPort | None = None,
    ) -> None:
        super().__init__(
            montar_bateria(sessao), perguntas or PerguntasSQL(sessao), canal, textos, config
        )


def registrar_apagamento_bateria(
    app: App, engine: AsyncEngine, config: LeituraConfiguracaoPort, relogio: RelogioPort
) -> None:
    """Independe da flag: desligar a coleta não cancela o apagamento."""

    @app.periodic(cron=CRON_APAGAR_BATERIA)
    @app.task(
        name=NOME_TAREFA_APAGAR_BATERIA,
        queue="default",
        queueing_lock=NOME_TAREFA_APAGAR_BATERIA,
        lock=NOME_TAREFA_APAGAR_BATERIA,
    )
    async def apagar_bateria(timestamp: int) -> None:
        async with AsyncSession(engine) as sessao:
            await ApagarBateriaEncerradaCasoDeUso(
                RepositorioBateriaSqlAlchemy(sessao), EventosSQL(sessao)
            ).executar(config.get("bateria_encerramento"), relogio.agora().astimezone(UTC))
            await sessao.commit()
