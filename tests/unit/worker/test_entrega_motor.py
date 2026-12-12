from dataclasses import replace

import pytest

from tehia.apps.worker.processador import EntregaMotor
from tehia.modulos.conversa.app.processar_entrada import Origem
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Err, Ok, Resultado

MENSAGEM = MensagemRecebida(
    canal="evolution",
    id_externo="evento-1",
    remetente="remetente-teste@s.whatsapp.net",
    tipo="texto",
    texto="oi",
    encaminhada=False,
    recebida_em="2026-12-11T19:00:00Z",
)


class MotorFalso:
    def __init__(self, resultado: Resultado[None, list[Erro]]) -> None:
        self.resultado = resultado
        self.chamadas: list[tuple[Entrada, bytes | None]] = []

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        self.chamadas.append((entrada, audio))
        return self.resultado


class BaixadorFalso:
    def __init__(self) -> None:
        self.baixadas: list[str] = []

    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        self.baixadas.append(mensagem.id_externo)
        return b"audio"


async def test_texto_vai_ao_motor_sem_baixar_audio() -> None:
    motor, baixador = MotorFalso(Ok(None)), BaixadorFalso()

    await EntregaMotor(motor, baixador).executar(MENSAGEM)

    assert motor.chamadas == [(MENSAGEM, None)]
    assert baixador.baixadas == []


async def test_audio_e_baixado_e_entregue_ao_motor() -> None:
    motor, baixador = MotorFalso(Ok(None)), BaixadorFalso()
    audio = replace(MENSAGEM, tipo="audio", texto="")

    await EntregaMotor(motor, baixador).executar(audio)

    assert motor.chamadas == [(audio, b"audio")]
    assert baixador.baixadas == ["evento-1"]


async def test_erro_do_motor_vira_excecao_para_a_fila_repetir() -> None:
    motor = MotorFalso(Err([Erro("motor.falhou", "falhou")]))

    with pytest.raises(RuntimeError, match=r"motor\.falhou"):
        await EntregaMotor(motor, BaixadorFalso()).executar(MENSAGEM)
