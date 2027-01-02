import asyncio
import os
from uuid import uuid4

import pytest
from sqlalchemy import text

from tehia.adaptadores.banco.mensagens_recebidas import MensagensRecebidasRepositorio
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.settings import Settings
from tehia.shared.portas.canal import MensagemRecebida


def _settings() -> Settings:
    return Settings(
        DATABASE_URL=os.environ.get(
            "DATABASE_URL", "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"
        ),
        EVOLUTION_API_KEY="x",
        WEBHOOK_APIKEY="x",
        CHAVE_MESTRA="x",
    )


@pytest.mark.integracao
@pytest.mark.asyncio
async def test_mensagem_pendente_e_deduplicada_e_removida_apos_processamento() -> None:
    settings = _settings()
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
async def test_entregas_simultaneas_da_mesma_mensagem_gravam_uma_pendente() -> None:
    engine = criar_engine(_settings())
    repositorio = MensagensRecebidasRepositorio(engine)
    id_externo = f"wai-{uuid4()}"
    mensagem = MensagemRecebida(
        canal="evolution",
        id_externo=id_externo,
        remetente="remetente-teste@s.whatsapp.net",
        tipo="texto",
        texto="duas entregas",
        encaminhada=False,
        recebida_em="",
    )

    try:
        resultados = await asyncio.gather(*(repositorio.registrar(mensagem) for _ in range(3)))
        assert resultados == [True, True, True]
        async with engine.connect() as conexao:
            total = await conexao.scalar(
                text("SELECT count(*) FROM mensagens_pendentes WHERE id_externo = :id"),
                {"id": id_externo},
            )
        assert total == 1
        await repositorio.concluir(id_externo)
        assert await repositorio.registrar(mensagem) is False
    finally:
        async with engine.begin() as conexao:
            await conexao.execute(
                text("DELETE FROM mensagens_recebidas WHERE id_externo = :id"),
                {"id": id_externo},
            )
        await engine.dispose()
