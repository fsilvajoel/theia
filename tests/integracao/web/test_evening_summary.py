"""Ensaio do resumo do fim do dia: contas da web ligadas ao WhatsApp, grupo de quatro."""

from datetime import timedelta
from uuid import uuid4

import pytest

from tehia.apps.worker.fechamento import CalendarioDesafioFixo, FechamentoNoturno
from tehia.apps.worker.fechamento_sql import EscoposSQL, ParticipantesSQL
from tehia.modulos.conversa.textos.carregador import Textos
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao

from .support import TODAY, Person, World, group

pytestmark = pytest.mark.integracao


async def _link(world: World, person: Person) -> str:
    number = f"55{uuid4().int % 10**11:011d}@s.whatsapp.net"
    await world.execute(
        "UPDATE usuarios SET canal = 'evolution', telefone = :phone, criado_em = :since "
        "WHERE id = :id",
        phone=number,
        since=world.clock.agora(),
        id=person.user_id,
    )
    return number


async def test_summary_goes_once_at_the_cut_only_to_who_did_something(world: World) -> None:
    crew = await group(world, "ana", "bia", "caio", "dani")
    ana, bia, caio, dani = crew.members
    numbers = {p.nickname: await _link(world, p) for p in (ana, bia, caio)}
    day = {"day": TODAY.isoformat()}
    for member in (ana, bia, dani):
        await member.post(f"/desafios/{crew.challenge_id}/marcar", day)
    assert (await ana.done(await ana.create_task("escrever o relatório"))).status_code == 200
    await ana.create_task("comprar papel")
    await caio.create_task("só anotada")

    canal = FakeCanal()
    config = FakeConfiguracao(valores={"fechamento_ativo": "true", "jogo_unico_ativo": "true"})
    closing = FechamentoNoturno(
        participantes=ParticipantesSQL(world.engine),
        abrir_escopo=EscoposSQL(world.engine, world.clock),
        calendario=CalendarioDesafioFixo(config),
        canal=canal,
        textos=Textos.carregar(),
        relogio=world.clock,
        config=config,
    )

    def received(person: Person) -> list[str]:
        return [body for to, body in canal.mensagens_enviadas if to == numbers[person.nickname]]

    # De meio-dia para 20h44 em São Paulo: o horário padrão ainda não chegou.
    world.advance(hours=8, minutes=44)
    await closing.executar()
    assert received(ana) == []

    world.advance(minutes=1)
    await closing.executar()
    world.clock.definir(world.clock.agora() + timedelta(minutes=5))
    await closing.executar()

    (from_ana,) = received(ana)
    assert "Pontos: 3" in from_ana
    assert "comprar papel" in from_ana
    assert "a turma está em 3 de 17 dias" in from_ana
    (from_bia,) = received(bia)
    assert "comprar papel" not in from_bia
    assert received(caio) == []
