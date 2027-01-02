"""Job de fechamento: corte no fuso, idempotência, falhas e texto do resumo."""

from collections.abc import AsyncIterator, Sequence
from contextlib import asynccontextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

import pytest
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.fechamento import FakeDias, FakeSequencias
from tests.fakes.pontos import FakePontuacao

from tehia.apps.worker.daily_summary import SummaryData
from tehia.apps.worker.fechamento import (
    CalendarioDesafioFixo,
    EscopoFechamento,
    FechamentoNoturno,
    Participante,
    RelatorioFechamento,
    SingleGameSummaryPort,
    dia_a_fechar,
    montar_resumo,
)
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.pontuacao.casos_de_uso.fechar_dia import FecharDiaCasoDeUso
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.resultado import Err, Resultado
from tehia.shared.streak import Streak

FUSO = "America/Sao_Paulo"
# 23h55 de 04/01/2027 em São Paulo (UTC-3).
CORTE = datetime(2027, 1, 5, 2, 55, tzinfo=UTC)
DIA = date(2027, 1, 4)


class CanalInstavel(FakeCanal):
    recusas: int = 1

    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        if self.recusas:
            self.recusas -= 1
            return Err(ErroCanal("CANAL_INDISPONIVEL", "indisponível"))
        return await super().enviar_texto(destino, texto)


class UnidadeFalsa:
    async def commit(self) -> None:
        return None

    async def rollback(self) -> None:
        return None


@dataclass
class Mundo:
    pessoas: list[Participante] = field(default_factory=list)
    pendentes: list[str] = field(default_factory=list)
    dias: FakeDias = field(default_factory=FakeDias)
    sequencias: FakeSequencias = field(default_factory=FakeSequencias)
    livro: FakePontuacao = field(default_factory=FakePontuacao)
    eventos: FakeEventos = field(default_factory=FakeEventos)
    canal: FakeCanal = field(default_factory=FakeCanal)
    quebrados: set[UsuarioId] = field(default_factory=set)
    resumo: SingleGameSummaryPort | None = None

    async def listar_ativos(self) -> list[Participante]:
        return self.pessoas

    async def para_depois(self, usuario_id: UsuarioId, ate: date, fuso: str) -> list[str]:
        if usuario_id in self.quebrados:
            raise RuntimeError("banco fora")
        return self.pendentes

    def pessoa(self, criado_em: datetime = datetime(2026, 12, 1, tzinfo=UTC)) -> Participante:
        pessoa = Participante(UsuarioId(uuid4()), FUSO, f"destino-{len(self.pessoas)}", criado_em)
        self.pessoas.append(pessoa)
        return pessoa

    def job(
        self, agora: datetime, flag: str | None = "true", single_game: str = "false"
    ) -> FechamentoNoturno:
        relogio = FakeRelogio(agora)
        valores = {} if flag is None else {"fechamento_ativo": flag}
        valores["jogo_unico_ativo"] = single_game
        config = FakeConfiguracao(valores)

        @asynccontextmanager
        async def abrir() -> AsyncIterator[EscopoFechamento]:
            yield EscopoFechamento(
                fechar=FecharDiaCasoDeUso(
                    self.dias, self.sequencias, self.livro, self.livro, relogio
                ),
                dias=self.dias,
                pendencias=self,
                eventos=self.eventos,
                unidade_trabalho=UnidadeFalsa(),
                single_game=self.resumo,
            )

        return FechamentoNoturno(
            participantes=self,
            abrir_escopo=abrir,
            calendario=CalendarioDesafioFixo(config),
            canal=self.canal,
            textos=Textos.carregar(),
            relogio=relogio,
            config=config,
        )


@pytest.mark.parametrize(
    ("instante", "fuso", "dia", "envia"),
    [
        (CORTE - timedelta(seconds=1), FUSO, DIA - timedelta(days=1), False),
        (CORTE, FUSO, DIA, True),
        (CORTE + timedelta(hours=2), FUSO, DIA, True),
        (CORTE + timedelta(hours=2, minutes=1), FUSO, DIA, False),
        (datetime(2027, 1, 4, 14, 55, tzinfo=UTC), "Asia/Tokyo", DIA, True),
        # Santiago, 03/04/2027: 24h volta para 23h e o corte acontece duas vezes.
        (datetime(2027, 4, 4, 2, 55, tzinfo=UTC), "America/Santiago", date(2027, 4, 3), True),
        (datetime(2027, 4, 4, 3, 55, tzinfo=UTC), "America/Santiago", date(2027, 4, 3), True),
        # Santiago, 04/09/2027: 24h salta para 1h.
        (datetime(2027, 9, 5, 4, 0, tzinfo=UTC), "America/Santiago", date(2027, 9, 4), True),
    ],
)
def test_dia_a_fechar_no_fuso(instante: datetime, fuso: str, dia: date, envia: bool) -> None:
    fechado, na_janela = dia_a_fechar(instante, fuso)

    assert fechado == dia
    assert na_janela is envia


async def test_envia_uma_vez_so_mesmo_reexecutando() -> None:
    mundo = Mundo(pendentes=["Pagar boleto"])
    pessoa = mundo.pessoa()

    primeiro = await mundo.job(CORTE).executar()
    segundo = await mundo.job(CORTE + timedelta(minutes=5)).executar()

    assert (primeiro, segundo) == (RelatorioFechamento(1, 0), RelatorioFechamento(0, 0))
    assert mundo.canal.mensagens_enviadas == [
        (
            pessoa.destino,
            "Hoje você fez 0 pontos. Sua meta era 10, e tudo bem: amanhã tem mais.\n"
            "Fica para amanhã: Pagar boleto.\n"
            "Dia 3 de 21 do desafio.",
        )
    ]
    assert [(e.tipo, dict(e.dados)) for e in mundo.eventos.registrados] == [
        ("resumo.enviado", {"pontos": 0, "meta": 10, "na_meta": False})
    ]


async def test_hora_repetida_nao_processa_duas_vezes() -> None:
    mundo = Mundo()
    mundo.pessoas.append(
        Participante(UsuarioId(uuid4()), "America/Santiago", "d", datetime(2027, 1, 1, tzinfo=UTC))
    )

    await mundo.job(datetime(2027, 4, 4, 2, 55, tzinfo=UTC)).executar()
    await mundo.job(datetime(2027, 4, 4, 3, 55, tzinfo=UTC)).executar()

    assert len(mundo.canal.mensagens_enviadas) == 1


@pytest.mark.parametrize("flag", [None, "false", ""])
async def test_desligado_nao_fecha_nem_envia(flag: str | None) -> None:
    mundo = Mundo()
    mundo.pessoa()

    await mundo.job(CORTE, flag).executar()

    assert mundo.dias.dias == {}
    assert mundo.canal.mensagens_enviadas == []


async def test_fora_da_janela_fecha_sem_enviar() -> None:
    mundo = Mundo()
    pessoa = mundo.pessoa()

    await mundo.job(CORTE + timedelta(hours=9)).executar()

    assert mundo.dias.dias[(pessoa.id, DIA)].fechado_em is not None
    assert mundo.canal.mensagens_enviadas == []


async def test_quem_entrou_depois_do_dia_nao_e_fechado() -> None:
    mundo = Mundo()
    mundo.pessoa(criado_em=datetime(2027, 1, 5, 12, 0, tzinfo=UTC))

    await mundo.job(CORTE + timedelta(hours=9)).executar()

    assert mundo.dias.dias == {}


async def test_recusa_do_canal_tenta_de_novo_sem_consumir_outro_coringa() -> None:
    mundo = Mundo(canal=CanalInstavel())
    pessoa = mundo.pessoa()

    primeiro = await mundo.job(CORTE).executar()
    estado = mundo.sequencias.estados[pessoa.id]
    segundo = await mundo.job(CORTE + timedelta(minutes=5)).executar()

    assert (primeiro, segundo) == (RelatorioFechamento(0, 1), RelatorioFechamento(1, 0))
    assert mundo.sequencias.estados[pessoa.id] == estado
    assert len(mundo.canal.mensagens_enviadas) == 1


async def test_falha_de_uma_pessoa_nao_impede_as_outras() -> None:
    mundo = Mundo()
    quebrada, boa = mundo.pessoa(), mundo.pessoa()
    mundo.quebrados.add(quebrada.id)

    relatorio = await mundo.job(CORTE).executar()

    assert relatorio == RelatorioFechamento(1, 1)
    assert [destino for destino, _ in mundo.canal.mensagens_enviadas] == [boa.destino]


def test_resumo_dentro_do_desafio_tem_tres_linhas_com_pontos() -> None:
    pendentes = ["Ligar\npara o banco", "x" * 200, "Comprar pão.", "quarta", "quinta"]

    texto = montar_resumo(Textos.carregar(), pendentes, 21, 8, 10, False)

    linhas = texto.split("\n")
    assert len(linhas) == 3
    assert linhas[0] == "Hoje você fez 8 pontos. Sua meta era 10, e tudo bem: amanhã tem mais."
    assert linhas[1].startswith("Fica para amanhã: Ligar para o banco; ")
    assert linhas[1].endswith("; Comprar pão e mais 2.")
    assert linhas[2] == "Dia 21 de 21 do desafio."

    batida = montar_resumo(Textos.carregar(), pendentes, 21, 12, 10, True).split("\n")
    assert batida[0] == "Hoje você fez 12 de 10 pontos."
    assert batida[2] == "Dia 21 de 21 do desafio."


def test_resumo_fora_do_desafio_tem_duas_linhas_com_pontos() -> None:
    pendentes = ["Ligar\npara o banco", "Comprar pão."]

    texto = montar_resumo(Textos.carregar(), pendentes, None, 8, 10, False)

    linhas = texto.split("\n")
    assert len(linhas) == 2
    assert linhas[0] == "Hoje você fez 8 pontos. Sua meta era 10, e tudo bem: amanhã tem mais."
    assert linhas[1] == "Fica para amanhã: Ligar para o banco; Comprar pão."


@pytest.mark.parametrize(
    ("dia", "numero"),
    [
        (date(2027, 1, 1), None),
        (date(2027, 1, 2), 1),
        (date(2027, 1, 22), 21),
        (date(2027, 1, 23), None),
    ],
)
async def test_calendario_do_desafio(dia: date, numero: int | None) -> None:
    calendario = CalendarioDesafioFixo(FakeConfiguracao({}))

    assert await calendario.dia_do_desafio(UsuarioId(uuid4()), dia) == numero


async def test_single_game_closes_the_day_without_sending_the_points_summary() -> None:
    mundo = Mundo()
    pessoa = mundo.pessoa()

    report = await mundo.job(CORTE, single_game="true").executar()

    assert report == RelatorioFechamento()
    assert mundo.canal.mensagens_enviadas == []
    assert (pessoa.id, DIA) in mundo.dias.dias


class FakeSummary(SingleGameSummaryPort):
    def __init__(self, *, on: bool = True, did_something: bool = True) -> None:
        self.on = on
        self.did_something = did_something
        self.sent: dict[UsuarioId, date] = {}

    async def reserve(self, user_id: UsuarioId, day: date) -> bool:
        last = self.sent.get(user_id)
        if not self.on or (last is not None and last >= day):
            return False
        self.sent[user_id] = day
        return True

    async def release(self, user_id: UsuarioId, day: date) -> None:
        self.sent[user_id] = day - timedelta(days=1)

    async def enabled(self, user_id: UsuarioId) -> bool:
        return self.on

    async def data(
        self, user_id: UsuarioId, day: date, now: datetime, pending: Sequence[str]
    ) -> SummaryData:
        active = frozenset({day}) if self.did_something else frozenset()
        return SummaryData(day, active, Streak(current=1), 3, pending, None)


@pytest.mark.parametrize(
    ("summary", "sent"),
    [
        (FakeSummary(), 1),
        (FakeSummary(on=False), 0),
        (FakeSummary(did_something=False), 0),
    ],
)
async def test_single_game_summary_respects_opt_out_and_idle_days(
    summary: FakeSummary, sent: int
) -> None:
    world = Mundo(resumo=summary)
    world.pessoa()
    job = world.job(DEFAULT_CUT, single_game="true")

    assert (await job.executar()).enviados == sent
    assert (await job.executar()).enviados == 0


# 20h45 de 04/01/2027 em São Paulo.
DEFAULT_CUT = datetime(2027, 1, 4, 23, 45, tzinfo=UTC)


def _person(world: Mundo, at: time | None, timezone: str = FUSO) -> Participante:
    person = replace(world.pessoa(), fuso=timezone, resumo_horario=at)
    world.pessoas[-1] = person
    return person


@pytest.mark.parametrize(
    ("at", "timezone", "instant", "day"),
    [
        (None, FUSO, DEFAULT_CUT - timedelta(minutes=5), None),
        (None, FUSO, DEFAULT_CUT, DIA),
        # Escolhido depois das 21h: vale mesmo assim.
        (time(23, 0), FUSO, datetime(2027, 1, 5, 2, 0, tzinfo=UTC), DIA),
        # Passou da meia-noite: ainda é o resumo do dia anterior.
        (time(23, 55), FUSO, datetime(2027, 1, 5, 3, 30, tzinfo=UTC), DIA),
        (time(12, 0), "Asia/Tokyo", datetime(2027, 1, 4, 3, 0, tzinfo=UTC), DIA),
        (time(20, 0), FUSO, DEFAULT_CUT + timedelta(hours=2), None),
    ],
)
async def test_summary_follows_the_time_of_each_person(
    at: time | None, timezone: str, instant: datetime, day: date | None
) -> None:
    summary = FakeSummary()
    world = Mundo(resumo=summary)
    person = _person(world, at, timezone)

    await world.job(instant, single_game="true").executar()

    assert summary.sent.get(person.id) == day


async def test_changing_the_time_does_not_send_twice_and_the_day_still_closes() -> None:
    world = Mundo(resumo=FakeSummary())
    person = _person(world, time(12, 0))

    noon = datetime(2027, 1, 4, 15, 0, tzinfo=UTC)
    assert (await world.job(noon, single_game="true").executar()).enviados == 1
    world.pessoas[0] = replace(person, resumo_horario=time(20, 45))
    assert (await world.job(DEFAULT_CUT, single_game="true").executar()).enviados == 0
    await world.job(CORTE, single_game="true").executar()

    assert len(world.canal.mensagens_enviadas) == 1
    assert world.dias.dias[(person.id, DIA)].fechado_em is not None
    assert [e.tipo for e in world.eventos.registrados] == ["resumo.enviado"]


async def test_refused_summary_releases_the_day() -> None:
    world = Mundo(resumo=FakeSummary(), canal=CanalInstavel())
    world.pessoa()
    job = world.job(DEFAULT_CUT, single_game="true")

    assert await job.executar() == RelatorioFechamento(0, 1)
    assert await job.executar() == RelatorioFechamento(1, 0)
