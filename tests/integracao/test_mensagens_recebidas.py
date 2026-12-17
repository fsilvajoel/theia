from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida


@pytest.mark.integracao
@pytest.mark.asyncio
async def test_mensagem_pendente_e_deduplicada_e_removida_apos_processamento() -> None:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    engine = criar_engine(settings)
    repositorio = MensagensRecebidasRepositorio(engine)
    id_externo = f"wai-{uuid4()}"
    mensagem = MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente="remetente-teste@s.whatsapp.net",
        tipo="texto",
        texto="teste-wa-abc123",
        encaminhada=False,
        recebida_em="2026-12-11T19:00:00Z",
    )

    try:
        assert await repositorio.registrar(mensagem) is True
        assert await repositorio.registrar(mensagem) is True
        pendente = await repositorio.buscar_pendente(id_externo)
        assert pendente is not None
        assert pendente.id_externo == id_externo
        assert pendente.remetente == mensagem.remetente
        assert pendente.texto == mensagem.texto

        await repositorio.concluir(id_externo)

        assert await repositorio.buscar_pendente(id_externo) is None
        assert await repositorio.registrar(mensagem) is False
    finally:
        async with engine.begin() as conexao:
            await conexao.execute(
                text(
                    "DELETE FROM mensagens_recebidas WHERE canal = 'evolution' AND id_externo = :id"
                ),
                {"id": id_externo},
            )
        await engine.dispose()


@pytest.mark.integracao
@pytest.mark.asyncio
async def test_registrar_apaga_pendentes_com_mais_de_24_horas() -> None:
    settings = Settings(
        DATABASE_URL="postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )
    engine = criar_engine(settings)
    repositorio = MensagensRecebidasRepositorio(engine)
    id_externo_velho = f"wai-{uuid4()}"
    id_externo_novo = f"wai-{uuid4()}"
    id_externo_trigger = f"wai-{uuid4()}"
    agora = datetime.now(UTC)
    velho_25h = agora - timedelta(hours=25)
    novo_23h = agora - timedelta(hours=23)

    try:
        async with engine.begin() as conexao:
            await conexao.execute(
                text(
                    """
                    INSERT INTO mensagens_recebidas (canal, id_externo, recebida_em)
                    VALUES (:canal, :id_externo, :recebida_em)
                    """
                ),
                {
                    "canal": "evolution",
                    "id_externo": id_externo_velho,
                    "recebida_em": velho_25h,
                },
            )
            await conexao.execute(
                text(
                    """
                    INSERT INTO mensagens_recebidas (canal, id_externo, recebida_em)
                    VALUES (:canal, :id_externo, :recebida_em)
                    """
                ),
                {
                    "canal": "evolution",
                    "id_externo": id_externo_novo,
                    "recebida_em": novo_23h,
                },
            )
            await conexao.execute(
                text(
                    """
                    INSERT INTO mensagens_pendentes
                        (canal, id_externo, remetente, tipo, texto, encaminhada, recebida_em)
                    VALUES
                        (:canal, :id_externo, :remetente, :tipo, :texto, :encaminhada, :recebida_em)
                    """
                ),
                {
                    "canal": "evolution",
                    "id_externo": id_externo_velho,
                    "remetente": "remetente-velho@s.whatsapp.net",
                    "tipo": "texto",
                    "texto": "mensagem velha 25h",
                    "encaminhada": False,
                    "recebida_em": velho_25h,
                },
            )
            await conexao.execute(
                text(
                    """
                    INSERT INTO mensagens_pendentes
                        (canal, id_externo, remetente, tipo, texto, encaminhada, recebida_em)
                    VALUES
                        (:canal, :id_externo, :remetente, :tipo, :texto, :encaminhada, :recebida_em)
                    """
                ),
                {
                    "canal": "evolution",
                    "id_externo": id_externo_novo,
                    "remetente": "remetente-novo@s.whatsapp.net",
                    "tipo": "texto",
                    "texto": "mensagem nova 23h",
                    "encaminhada": False,
                    "recebida_em": novo_23h,
                },
            )

        mensagem_trigger = MensagemRecebida(
            canal="evolution",
            id_externo=id_externo_trigger,
            remetente="remetente-trigger@s.whatsapp.net",
            tipo="texto",
            texto="trigger limpeza",
            encaminhada=False,
            recebida_em=agora.isoformat(),
        )
        await repositorio.registrar(mensagem_trigger)

        pendente_velha = await repositorio.buscar_pendente(id_externo_velho)
        pendente_nova = await repositorio.buscar_pendente(id_externo_novo)

        assert pendente_velha is None, "Mensagem com 25h deve ser apagada"
        assert pendente_nova is not None, "Mensagem com 23h deve ser mantida"
        assert pendente_nova.id_externo == id_externo_novo
    finally:
        async with engine.begin() as conexao:
            await conexao.execute(
                text(
                    "DELETE FROM mensagens_recebidas "
                    "WHERE canal = 'evolution' AND id_externo IN (:id1, :id2, :id3)"
                ),
                {"id1": id_externo_trigger, "id2": id_externo_velho, "id3": id_externo_novo},
            )
            await conexao.execute(
                text(
                    "DELETE FROM mensagens_pendentes "
                    "WHERE canal = 'evolution' AND id_externo IN (:id1, :id2)"
                ),
                {"id1": id_externo_velho, "id2": id_externo_novo},
            )
        await engine.dispose()
