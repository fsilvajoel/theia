"""Logs de falha da transcrição: só códigos, nunca texto, remetente nem áudio."""

from structlog.testing import capture_logs
from tests.unit.conversa.test_processar_entrada import ORIGEM, REMETENTE, _montar, _msg


async def test_transcricao_com_erro_loga_codigo_sem_dados_do_usuario() -> None:
    c = _montar(transcricao=None)
    with capture_logs() as logs:
        await c.uc.executar(_msg("", tipo="audio"), audio=b"\x00", origem=ORIGEM)
    eventos = [e for e in logs if e["event"] == "conversa.transcricao_falhou"]
    assert len(eventos) == 1
    assert eventos[0]["codigo"] == "transcricao.falhou"
    assert REMETENTE not in repr(logs)
    assert "m1" not in repr(logs)


async def test_transcricao_vazia_loga_evento() -> None:
    c = _montar(transcricao="   ")
    with capture_logs() as logs:
        await c.uc.executar(_msg("", tipo="audio"), audio=b"\x00", origem=ORIGEM)
    assert [e["event"] for e in logs] == ["conversa.transcricao_vazia"]


async def test_audio_ausente_loga_evento() -> None:
    c = _montar()
    with capture_logs() as logs:
        await c.uc.executar(_msg("", tipo="audio"), origem=ORIGEM)
    assert [e["event"] for e in logs] == ["conversa.audio_ausente"]
    assert REMETENTE not in repr(logs)
