"""Job de check-in: horário no fuso, idempotência, falhas e texto das pendências."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

import pytest
from procrastinate import App
from procrastinate.testing import InMemoryConnector
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.registro_execucao import FakeRegistroExecucao

from tehia.apps.worker.checkin import (
    CRON_CHECKIN,
    NOME_TAREFA_CHECKIN,
    Convidado,
    EnvioCheckin,
    EscopoCheckin,
    PerguntaBateriaPort,
    RelatorioCheckin,
    dia_do_checkin,
    montar_texto,
    registrar_checkin,
)
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import ErroCanal, ReciboEnvio
from tehia.shared.resultado import Err, Resultado

FUSO = "America/Sao_Paulo"
HORARIO = time(9, 0)
# 09:00 de 04/01/2027 em São Paulo (UTC-3).
AGORA = datetime(2027, 1, 4, 12, 0, tzinfo=UTC)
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
    convidados: list[Convidado] = field(default_factory=list)
    pendentes: dict[UsuarioId, list[str]] = field(default_factory=dict)
    pausados: set[UsuarioId] = field(default_factory=set)
    quebrados: set[UsuarioId] = field(default_factory=set)
    registro: FakeRegistroExecucao = field(default_factory=FakeRegistroExecucao)
    eventos: FakeEventos = field(default_factory=FakeEventos)
    canal: FakeCanal = field(default_factory=FakeCanal)
    bateria: PerguntaBateriaPort | None = None

    async def listar_ativos(self) -> list[Convidado]:
        return self.convidados

    async def continua_ativo(self, usuario_id: UsuarioId) -> bool:
        return usuario_id not in self.pausados

    async def para_depois(self, usuario_id: UsuarioId, ate: date, fuso: str) -> list[str]:
        if usuario_id in self.quebrados:
            raise RuntimeError("banco fora")
        return self.pendentes.get(usuario_id, [])

    def convidado(
        self,
        horario: time = HORARIO,
        consentiu_em: datetime = datetime(2027, 1, 1, tzinfo=UTC),
    ) -> Convidado:
        pessoa = Convidado(
            id=UsuarioId(uuid4()),
            fuso=FUSO,
            destino=f"destino-{len(self.convidados)}",
            horario=horario,
            consentiu_em=consentiu_em,
        )
        self.convidados.append(pessoa)
        return pessoa

    @asynccontextmanager
    async def abrir(self) -> AsyncIterator[EscopoCheckin]:
        yield EscopoCheckin(
            registro=self.registro,
            pendencias=self,
            eventos=self.eventos,
            unidade_trabalho=UnidadeFalsa(),
            bateria=self.bateria,
        )

    def job(self, agora: datetime) -> EnvioCheckin:
        relogio = FakeRelogio(agora)
        return EnvioCheckin(
            participantes=self,
            abrir_escopo=self.abrir,
            canal=self.canal,
            textos=Textos.carregar(),
            relogio=relogio,
        )


@pytest.mark.parametrize(
    ("agora", "fuso", "horario", "dia_esperado"),
    [
        # no horário: 12:00 UTC = 09:00 SP
        (
            datetime(2027, 1, 4, 12, 0, tzinfo=UTC),
            "America/Sao_Paulo",
            time(9, 0),
            date(2027, 1, 4),
        ),
        # 1h depois ainda na janela
        (
            datetime(2027, 1, 4, 13, 0, tzinfo=UTC),
            "America/Sao_Paulo",
            time(9, 0),
            date(2027, 1, 4),
        ),
        # exatamente 2h depois ainda na janela
        (
            datetime(2027, 1, 4, 14, 0, tzinfo=UTC),
            "America/Sao_Paulo",
            time(9, 0),
            date(2027, 1, 4),
        ),
        # antes do horário: 11:00 UTC = 08:00 SP
        (
            datetime(2027, 1, 4, 11, 0, tzinfo=UTC),
            "America/Sao_Paulo",
            time(9, 0),
            None,
        ),
        # depois da janela (2h01)
        (
            datetime(2027, 1, 4, 14, 1, tzinfo=UTC),
            "America/Sao_Paulo",
            time(9, 0),
            None,
        ),
        # virada de meia-noite: 23:30, agora 00:10 no dia seguinte → ontem
        (
            datetime(2027, 1, 5, 3, 10, tzinfo=UTC),
            "America/Sao_Paulo",
            time(23, 30),
            date(2027, 1, 4),
        ),
    ],
)
def test_dia_do_checkin(
    agora: datetime, fuso: str, horario: time, dia_esperado: date | None
) -> None:
    assert dia_do_checkin(agora, fuso, horario) == dia_esperado


async def test_envia_no_horario() -> None:
    mundo = Mundo()
    pessoa = mundo.convidado(consentiu_em=datetime(2027, 1, 1, tzinfo=UTC))

    relatorio = await mundo.job(AGORA).executar()

    assert relatorio == RelatorioCheckin(1, 0)
    assert mundo.canal.mensagens_enviadas == [
        (
            pessoa.destino,
            "Oi! Chegou o seu check-in do dia. O que você quer lembrar hoje? "
            "Pode mandar por texto ou áudio.",
        )
    ]
    assert f"checkin:{pessoa.id}:{DIA.isoformat()}" in mundo.registro.chaves
    assert [(e.tipo, dict(e.dados)) for e in mundo.eventos.registrados] == [("checkin.enviado", {})]


class BateriaQuebrada:
    async def perguntar(
        self, usuario_id: UsuarioId, destino: str, fuso: str, agora: datetime
    ) -> None:
        raise RuntimeError("canal fora")


async def test_falha_na_pergunta_de_bateria_nao_desfaz_o_checkin() -> None:
    mundo = Mundo(bateria=BateriaQuebrada())
    mundo.convidado()

    relatorio = await mundo.job(AGORA).executar()
    repetido = await mundo.job(AGORA).executar()

    assert relatorio == RelatorioCheckin(1, 0)
    assert repetido == RelatorioCheckin(0, 0)
    assert len(mundo.canal.mensagens_enviadas) == 1


async def test_nao_envia_antes_do_horario() -> None:
    mundo = Mundo()
    mundo.convidado()

    antes = datetime(2027, 1, 4, 11, 0, tzinfo=UTC)  # 08:00 SP

    relatorio = await mundo.job(antes).executar()

    assert relatorio == RelatorioCheckin(0, 0)
    assert mundo.canal.mensagens_enviadas == []


async def test_nao_envia_depois_da_janela() -> None:
    mundo = Mundo()
    mundo.convidado()

    depois = datetime(2027, 1, 4, 15, 0, tzinfo=UTC)  # 12:00 SP, 3h depois

    relatorio = await mundo.job(depois).executar()

    assert relatorio == RelatorioCheckin(0, 0)
    assert mundo.canal.mensagens_enviadas == []


async def test_uma_vez_so_mesmo_reexecutando() -> None:
    mundo = Mundo()
    mundo.convidado(consentiu_em=datetime(2027, 1, 1, tzinfo=UTC))

    primeiro = await mundo.job(AGORA).executar()
    segundo = await mundo.job(AGORA + timedelta(minutes=5)).executar()

    assert (primeiro, segundo) == (RelatorioCheckin(1, 0), RelatorioCheckin(0, 0))
    assert len(mundo.canal.mensagens_enviadas) == 1


async def test_envia_de_novo_no_dia_seguinte() -> None:
    mundo = Mundo()
    mundo.convidado(consentiu_em=datetime(2027, 1, 1, tzinfo=UTC))

    primeiro = await mundo.job(AGORA).executar()  # 04/01 09:00 SP
    segundo = await mundo.job(AGORA + timedelta(days=1)).executar()  # 05/01 09:00 SP

    assert (primeiro, segundo) == (RelatorioCheckin(1, 0), RelatorioCheckin(1, 0))
    assert len(mundo.canal.mensagens_enviadas) == 2


async def test_pausado_no_meio_da_rodada_nao_recebe() -> None:
    mundo = Mundo()
    pessoa = mundo.convidado(consentiu_em=datetime(2027, 1, 1, tzinfo=UTC))
    mundo.pausados.add(pessoa.id)

    relatorio = await mundo.job(AGORA).executar()

    assert relatorio == RelatorioCheckin(0, 0)
    assert mundo.canal.mensagens_enviadas == []


async def test_cadastro_posterior_ao_horario_nao_recebe() -> None:
    mundo = Mundo()
    # consentiu_em depois do instante agendado (09:30 SP > 09:00 SP)
    mundo.convidado(consentiu_em=datetime(2027, 1, 4, 12, 30, tzinfo=UTC))

    relatorio = await mundo.job(AGORA).executar()  # 09:00 SP

    assert relatorio == RelatorioCheckin(0, 0)
    assert mundo.canal.mensagens_enviadas == []


async def test_recusa_do_canal_tenta_de_novo_na_rodada_seguinte() -> None:
    mundo = Mundo(canal=CanalInstavel())
    pessoa = mundo.convidado(consentiu_em=datetime(2027, 1, 1, tzinfo=UTC))

    primeiro = await mundo.job(AGORA).executar()
    segundo = await mundo.job(AGORA + timedelta(minutes=5)).executar()

    assert (primeiro, segundo) == (RelatorioCheckin(0, 1), RelatorioCheckin(1, 0))
    assert f"checkin:{pessoa.id}:{DIA.isoformat()}" in mundo.registro.chaves
    assert len(mundo.canal.mensagens_enviadas) == 1


async def test_falha_de_uma_pessoa_nao_impede_as_outras() -> None:
    mundo = Mundo()
    quebrada, boa = mundo.convidado(), mundo.convidado()
    mundo.quebrados.add(quebrada.id)

    relatorio = await mundo.job(AGORA).executar()

    assert relatorio == RelatorioCheckin(1, 1)
    assert [destino for destino, _ in mundo.canal.mensagens_enviadas] == [boa.destino]


async def test_falha_de_leitura_nao_gasta_o_checkin_do_dia() -> None:
    mundo = Mundo()
    pessoa = mundo.convidado()
    mundo.quebrados.add(pessoa.id)

    primeiro = await mundo.job(AGORA).executar()
    mundo.quebrados.clear()
    segundo = await mundo.job(AGORA + timedelta(minutes=5)).executar()

    assert (primeiro, segundo) == (RelatorioCheckin(0, 1), RelatorioCheckin(1, 0))


def test_texto_sem_tarefas() -> None:
    texto = montar_texto(Textos.carregar(), [])

    assert texto == (
        "Oi! Chegou o seu check-in do dia. O que você quer lembrar hoje? "
        "Pode mandar por texto ou áudio."
    )


def test_texto_com_pendencias() -> None:
    texto = montar_texto(Textos.carregar(), ["Ligar para o banco", "Pagar boleto"])

    assert texto == (
        "Oi! Chegou o seu check-in do dia. Para hoje: Ligar para o banco; "
        "Pagar boleto. Se surgir mais alguma coisa, é só mandar."
    )


def test_texto_com_mais_de_tres_pendencias() -> None:
    pendentes = [
        "Ligar para o banco",
        "Pagar boleto",
        "Comprar pão",
        "Marcar consulta",
        "Levar o cachorro",
    ]
    texto = montar_texto(Textos.carregar(), pendentes)

    assert texto == (
        "Oi! Chegou o seu check-in do dia. Para hoje: Ligar para o banco; "
        "Pagar boleto; Comprar pão e mais 2. Se surgir mais alguma coisa, "
        "é só mandar."
    )


async def test_virada_de_meia_noite() -> None:
    mundo = Mundo()
    pessoa = mundo.convidado(horario=time(23, 30), consentiu_em=datetime(2027, 1, 1, tzinfo=UTC))
    # 00:10 de 05/01 em SP = 03:10 UTC de 05/01
    agora = datetime(2027, 1, 5, 3, 10, tzinfo=UTC)

    relatorio = await mundo.job(agora).executar()

    assert relatorio == RelatorioCheckin(1, 0)
    assert mundo.canal.mensagens_enviadas == [
        (
            pessoa.destino,
            "Oi! Chegou o seu check-in do dia. O que você quer lembrar hoje? "
            "Pode mandar por texto ou áudio.",
        )
    ]
    assert f"checkin:{pessoa.id}:{date(2027, 1, 4).isoformat()}" in mundo.registro.chaves


def test_periodica_roda_a_cada_cinco_minutos() -> None:
    app = App(connector=InMemoryConnector())

    registrar_checkin(app, Mundo().job(AGORA))

    [periodica] = app.periodic_registry.periodic_tasks.values()
    assert (periodica.task.name, periodica.cron) == (NOME_TAREFA_CHECKIN, CRON_CHECKIN)
    assert periodica.task.queueing_lock == NOME_TAREFA_CHECKIN
