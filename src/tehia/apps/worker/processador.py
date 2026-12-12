import re
from typing import Protocol

from tehia.shared.portas.canal import CanalPort, MensagemRecebida
from tehia.shared.portas.mensagens import MensagensRecebidasPort
from tehia.shared.resultado import Err

from .tarefas import BaixadorAudio
from .tarefas import ProcessadorEntrada as MotorConversa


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

    async def executar(self, mensagem: MensagemRecebida) -> None:
        texto_de_teste = re.fullmatch(r"teste-wa-[A-Za-z0-9-]{1,48}", mensagem.texto) is not None
        if (
            self._eco_ativo
            and mensagem.tipo == "texto"
            and mensagem.remetente == self._destino_teste
            and mensagem.remetente.endswith("@s.whatsapp.net")
            and not mensagem.encaminhada
            and texto_de_teste
        ):
            resultado = await self._canal.enviar_texto(mensagem.remetente, mensagem.texto)
            if isinstance(resultado, Err):
                raise RuntimeError(resultado.erro.codigo)


class EntregaMotor:
    """Entrega a mensagem pendente ao motor de conversa (``ProcessarEntrada``).

    Áudio é baixado só para a transcrição e nunca guardado. Erro do motor vira
    exceção para a fila tentar de novo.
    """

    def __init__(self, motor: MotorConversa, baixador: BaixadorAudio) -> None:
        self._motor = motor
        self._baixador = baixador

    async def executar(self, mensagem: MensagemRecebida) -> None:
        audio = await self._baixador.baixar(mensagem) if mensagem.tipo == "audio" else None
        resultado = await self._motor.executar(mensagem, audio=audio)
        if isinstance(resultado, Err):
            codigos = ",".join(erro.codigo for erro in resultado.erro)
            raise RuntimeError(f"motor falhou: {codigos}")
