"""Meta, fechamento e resgate na conclusão, com portas falsas."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias, FakeSequencias
from tests.fakes.pontos import FakePontuacao

from tehia.modulos.pontuacao.casos_de_uso import (
    DefinirMetaCasoDeUso,
    DefinirMetaIn,
    FecharDiaCasoDeUso,
    FecharDiaIn,
    LivroPontosComResgate,
    RegistrarPontosCasoDeUso,
    SugerirMetaCasoDeUso,
    SugerirMetaIn,
)
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.dominio.sequencia import EstadoSequencia, Situacao
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.pontos import LancamentoPontos

HOJE = date(2027, 1, 6)
ONTEM = HOJE - timedelta(days=1)
AGORA = datetime(2027, 1, 7, 2, 55, tzinfo=UTC)
USUARIO = UsuarioId(uuid4())


def _lancamento(peso: PesoTarefa) -> LancamentoPontos:
    return LancamentoPontos(USUARIO, uuid4(), peso, HOJE.isoformat())


async def test_meta_usa_so_os_sete_dias_anteriores_fechados() -> None:
    dias = FakeDias()
    for atraso, pontos in ((8, 100), (7, 6), (1, 8), (0, 50)):
        dia = HOJE - timedelta(days=atraso)
        await dias.fechar(Dia(USUARIO, dia, 10, pontos, fechado_em=AGORA))
    await dias.definir_meta(USUARIO, HOJE - timedelta(days=2), 30)

    sugerir = SugerirMetaCasoDeUso(dias)

    assert await sugerir.executar(SugerirMetaIn(USUARIO, HOJE)) == 7
    assert await sugerir.executar(SugerirMetaIn(USUARIO, HOJE, fator=0.6)) == 4


async def test_fecha_com_a_meta_escolhida_e_nao_muda_depois() -> None:
    dias, sequencias, livro = FakeDias(), FakeSequencias(), FakePontuacao()
    definir = DefinirMetaCasoDeUso(dias)
    assert await definir.executar(DefinirMetaIn(USUARIO, HOJE, 1)) == 3
    await RegistrarPontosCasoDeUso(livro).lancar(_lancamento(PesoTarefa.MEDIA))
    fechar = FecharDiaCasoDeUso(dias, sequencias, livro, livro, FakeRelogio(AGORA))

    primeiro = await fechar.executar(FecharDiaIn(USUARIO, HOJE))
    await RegistrarPontosCasoDeUso(livro).lancar(_lancamento(PesoTarefa.CRITICA))
    segundo = await fechar.executar(FecharDiaIn(USUARIO, HOJE))

    assert (primeiro.meta, primeiro.pontos, primeiro.na_meta) == (3, 3, True)
    assert primeiro.situacao == Situacao.NA_META
    assert segundo == primeiro
    assert sequencias.estados[USUARIO].atual == 1
    assert await definir.executar(DefinirMetaIn(USUARIO, HOJE, 20)) is None


async def test_conclusao_pesada_no_dia_seguinte_resgata_uma_vez() -> None:
    sequencias, livro = FakeSequencias(), FakePontuacao()
    sequencias.estados[USUARIO] = EstadoSequencia(maior=4, quebrada_em=ONTEM, antes_da_quebra=4)
    comum = LivroPontosComResgate(RegistrarPontosCasoDeUso(livro), sequencias)

    leve = await comum.lancar(_lancamento(PesoTarefa.LEVE))
    assert leve.sequencia_restaurada is False

    pesada = _lancamento(PesoTarefa.MEDIA)
    assert (await comum.lancar(pesada)).sequencia_restaurada is True
    assert (await comum.lancar(pesada)).sequencia_restaurada is False
    assert (await comum.lancar(_lancamento(PesoTarefa.CRITICA))).sequencia_restaurada is False
    assert sequencias.estados[USUARIO].atual == 4
    assert (await comum.saldo(USUARIO, HOJE.isoformat())).pontos_do_dia == 9


async def test_fechamento_aplica_resgate_que_a_conclusao_nao_aplicou() -> None:
    dias, sequencias, livro = FakeDias(), FakeSequencias(), FakePontuacao()
    sequencias.estados[USUARIO] = EstadoSequencia(maior=4, quebrada_em=ONTEM, antes_da_quebra=4)
    await RegistrarPontosCasoDeUso(livro).lancar(_lancamento(PesoTarefa.MEDIA))
    fechar = FecharDiaCasoDeUso(dias, sequencias, livro, livro, FakeRelogio(AGORA))

    fechado = await fechar.executar(FecharDiaIn(USUARIO, HOJE))

    assert fechado.situacao == Situacao.RESGATADA
    assert sequencias.estados[USUARIO].atual == 4
