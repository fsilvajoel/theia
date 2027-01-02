import re
import time
from datetime import UTC, datetime
from typing import Protocol

import structlog

from tehia.shared.portas.canal import CanalPort, MensagemRecebida
from tehia.shared.portas.crise import DetectorCrisePort
from tehia.shared.portas.mensagens import MensagensRecebidasPort
from tehia.shared.resultado import Err
from tehia.shared.timings import collect_timings, measure_stage

from .db_metrics import install_db_metrics
from .tarefas import BaixadorAudio
from .tarefas import ProcessadorEntrada as MotorConversa

_log = structlog.get_logger()
install_db_metrics()

# Campo do log -> etapa medida. ``ia_ms`` acontece dentro de ``roteamento_ms``.
_STAGE_FIELDS = {
    "download_ms": "download",
    "preparo_ms": "preparation",
    "identificacao_ms": "identification",
    "transcricao_ms": "transcription",
    "estado_ms": "state",
    "roteamento_ms": "routing",
    "ia_ms": "ai",
    "gravacao_ms": "persistence",
}


def _queue_wait_ms(received_at: str) -> int | None:
    """Da gravação da mensagem até agora; ``None`` sem instante legível com fuso."""
    try:
        received = datetime.fromisoformat(received_at)
    except ValueError:
        return None
    if received.tzinfo is None:
        return None
    return max(0, round((datetime.now(UTC) - received).total_seconds() * 1000))


class ProcessadorEntrada(Protocol):
    async def executar(self, entrada: MensagemRecebida) -> None: ...


class ProcessadorMensagem(Protocol):
    async def executar(self, mensagem_id: str) -> None: ...


class ConsumidorMensagens:
    def __init__(
        self,
        mensagens: MensagensRecebidasPort,
        processador: ProcessadorEntrada,
    ) -> None:
        self._mensagens = mensagens
        self._processador = processador

    async def executar(self, mensagem_id: str) -> None:
        mensagem = await self._mensagens.buscar_pendente(mensagem_id)
        if mensagem is None:
            return
        await self._processador.executar(mensagem)
        await self._mensagens.concluir(mensagem_id)


class ProcessadorEco:
    def __init__(
        self,
        canal: CanalPort,
        eco_ativo: bool,
        destino_teste: str,
    ) -> None:
        self._canal = canal
        self._eco_ativo = eco_ativo
        self._destino_teste = destino_teste

    def e_teste(self, mensagem: MensagemRecebida) -> bool:
        """Eco ligado, remetente autorizado e texto ``teste-wa-<nonce>``."""
        texto_de_teste = re.fullmatch(r"teste-wa-[A-Za-z0-9-]{1,48}", mensagem.texto) is not None
        return (
            self._eco_ativo
            and mensagem.tipo == "texto"
            and mensagem.remetente == self._destino_teste
            and mensagem.remetente.endswith("@s.whatsapp.net")
            and not mensagem.encaminhada
            and texto_de_teste
        )

    async def executar(self, mensagem: MensagemRecebida) -> None:
        if self.e_teste(mensagem):
            resultado = await self._canal.enviar_texto(mensagem.remetente, mensagem.texto)
            if isinstance(resultado, Err):
                _log.error("mensagem.envio_falhou", codigo=resultado.erro.codigo)
                raise RuntimeError(resultado.erro.codigo)


class EntregaMotor:
    """Entrega a mensagem pendente ao motor de conversa (``ProcessarEntrada``).

    Áudio é baixado só para a transcrição e nunca guardado. Erro do motor vira
    exceção para a fila tentar de novo. Com ``eco`` (``ECO_ATIVO``), a mensagem
    de teste controlado do remetente autorizado volta como eco, mas só depois
    da guarda de crise (sem IA): texto com sinal de crise vai ao motor.
    """

    def __init__(
        self,
        motor: MotorConversa,
        baixador: BaixadorAudio,
        eco: ProcessadorEco | None = None,
        detector: DetectorCrisePort | None = None,
    ) -> None:
        self._motor = motor
        self._baixador = baixador
        self._eco = eco
        self._detector = detector

    async def executar(self, mensagem: MensagemRecebida) -> None:
        inicio = time.monotonic()
        queue_ms = _queue_wait_ms(mensagem.recebida_em)
        if self._eco is not None and self._eco.e_teste(mensagem):
            sem_crise = self._detector is None or self._detector.detectar(mensagem.texto) is None
            if sem_crise:
                await self._eco.executar(mensagem)
                return
        with collect_timings() as timings:
            audio = None
            if mensagem.tipo == "audio":
                with measure_stage("download"):
                    audio = await self._baixador.baixar(mensagem)
            resultado = await self._motor.executar(mensagem, audio=audio)
        if isinstance(resultado, Err):
            codigos = ",".join(erro.codigo for erro in resultado.erro)
            _log.error("mensagem.motor_falhou", id_externo=mensagem.id_externo, codigo=codigos)
            raise RuntimeError(f"motor falhou: {codigos}")
        latency_ms = round((time.monotonic() - inicio) * 1000)
        _log.info(
            "mensagem.processada",
            id_externo=mensagem.id_externo,
            tipo=mensagem.tipo,
            latencia_ms=latency_ms,
            # Sem marca de decisão (nada a responder), tudo foi decisão.
            decisao_ms=latency_ms if timings.decision_ms is None else timings.decision_ms,
            envio_ms=timings.send_ms,
            fila_ms=queue_ms,
            idas_banco=timings.db_trips,
            banco_ms=round(timings.db_seconds * 1000),
            **{name: timings.stage_ms(stage) for name, stage in _STAGE_FIELDS.items()},
        )
