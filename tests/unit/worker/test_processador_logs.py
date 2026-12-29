"""Logs de correlação da entrega ao motor: sem texto, remetente ou destino."""

from collections.abc import Mapping, Sequence

import pytest
from structlog.testing import capture_logs

from tehia.apps.worker.processador import EntregaMotor, ProcessadorEco
from tehia.modulos.conversa.app.processar_entrada import Origem
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import ErroCanal, MensagemRecebida
from tehia.shared.resultado import Err, Ok, Resultado
from tehia.shared.timings import add_send_ms, mark_decided

REMETENTE = "remetente-secreto@s.whatsapp.net"
TEXTO = "texto-privado-da-mensagem"

MENSAGEM = MensagemRecebida(
    canal="evolution",
    id_externo="evento-9",
    remetente=REMETENTE,
    tipo="texto",
    texto=TEXTO,
    encaminhada=False,
    recebida_em="2026-12-11T19:00:00Z",
)


class MotorFalso:
    def __init__(self, resultado: Resultado[None, list[Erro]]) -> None:
        self.resultado = resultado

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        return self.resultado


class BaixadorFalso:
    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None:
        return None


class CanalFalho:
    async def enviar_texto(self, destino: str, texto: str) -> Err[ErroCanal]:
        return Err(ErroCanal(codigo="canal.falha_envio", mensagem="falhou"))


def _sem_dados_privados(eventos: Sequence[Mapping[str, object]]) -> None:
    for evento in eventos:
        for valor in evento.values():
            assert TEXTO not in str(valor)
            assert REMETENTE not in str(valor)


async def test_sucesso_loga_mensagem_processada() -> None:
    with capture_logs() as eventos:
        await EntregaMotor(MotorFalso(Ok(None)), BaixadorFalso()).executar(MENSAGEM)

    processadas = [e for e in eventos if e["event"] == "mensagem.processada"]
    assert len(processadas) == 1
    assert processadas[0]["id_externo"] == "evento-9"
    assert processadas[0]["tipo"] == "texto"
    assert isinstance(processadas[0]["latencia_ms"], int)
    _sem_dados_privados(eventos)


async def test_motor_com_erro_loga_codigos_e_mantem_excecao() -> None:
    erros = [Erro(codigo="http_402", mensagem="x"), Erro(codigo="outro", mensagem="y")]
    with capture_logs() as eventos, pytest.raises(RuntimeError, match="motor falhou"):
        await EntregaMotor(MotorFalso(Err(erros)), BaixadorFalso()).executar(MENSAGEM)

    falhas = [e for e in eventos if e["event"] == "mensagem.motor_falhou"]
    assert len(falhas) == 1
    assert falhas[0]["id_externo"] == "evento-9"
    assert falhas[0]["codigo"] == "http_402,outro"
    assert not any(e["event"] == "mensagem.processada" for e in eventos)
    _sem_dados_privados(eventos)


async def test_eco_com_envio_falho_loga_codigo_e_levanta() -> None:
    mensagem = MensagemRecebida(
        canal="evolution",
        id_externo="evento-10",
        remetente=REMETENTE,
        tipo="texto",
        texto="teste-wa-abc123",
        encaminhada=False,
        recebida_em="2026-12-11T19:00:00Z",
    )
    eco = ProcessadorEco(CanalFalho(), True, REMETENTE)  # type: ignore[arg-type]
    with capture_logs() as eventos, pytest.raises(RuntimeError, match="canal.falha_envio"):
        await EntregaMotor(MotorFalso(Ok(None)), BaixadorFalso(), eco).executar(mensagem)

    falhas = [e for e in eventos if e["event"] == "mensagem.envio_falhou"]
    assert len(falhas) == 1
    assert falhas[0]["codigo"] == "canal.falha_envio"
    for evento in eventos:
        for valor in evento.values():
            assert REMETENTE not in str(valor)
            assert "teste-wa-abc123" not in str(valor)


class MotorCronometrado(MotorFalso):
    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        mark_decided()
        add_send_ms(1500)
        return self.resultado


async def test_mensagem_processada_traz_tempo_de_decisao_e_de_envio() -> None:
    with capture_logs() as eventos:
        await EntregaMotor(MotorCronometrado(Ok(None)), BaixadorFalso()).executar(MENSAGEM)

    processada = next(e for e in eventos if e["event"] == "mensagem.processada")
    assert isinstance(processada["decisao_ms"], int)
    assert processada["envio_ms"] == 1500
    _sem_dados_privados(eventos)


async def test_sem_envio_a_decisao_vale_o_tempo_todo() -> None:
    with capture_logs() as eventos:
        await EntregaMotor(MotorFalso(Ok(None)), BaixadorFalso()).executar(MENSAGEM)

    processada = next(e for e in eventos if e["event"] == "mensagem.processada")
    assert processada["decisao_ms"] == processada["latencia_ms"]
    assert processada["envio_ms"] == 0
