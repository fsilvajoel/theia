"""Cada linha da tabela de junção, com dados reais nas duas contas."""

from datetime import time
from uuid import UUID, uuid4

import pytest
from sqlalchemy import text

from tehia.adaptadores.banco import account_merge
from tehia.adaptadores.banco.account_merge import SqlAccountMerge
from tehia.shared.ids import UsuarioId
from tests.integracao.juncao.support import EARLIER, NOT_BY_ID, NOW, TODAY, Database, day

pytestmark = pytest.mark.integracao


async def _pair(db: Database) -> tuple[UUID, UUID]:
    """(sobrevivente do WhatsApp, absorvida da web)."""
    return await db.account(phone=uuid4().hex), await db.account()


async def test_no_row_keeps_the_absorbed_id(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    third = await db.account()
    await db.everything(survivor, absorbed)
    await db.everything(absorbed, third)
    before = await db.references(absorbed)
    empty = {column for column, count in before.items() if not count and column not in NOT_BY_ID}
    assert not empty, f"o teste não semeia: {sorted(empty)}"
    totals = await db.totals(survivor, absorbed)
    active = await db.active_days(survivor, absorbed)

    await db.merge(survivor, absorbed)

    left = {column: count for column, count in (await db.references(absorbed)).items() if count}
    assert not left
    assert await db.totals(survivor) == totals
    assert await db.active_days(survivor) == active


async def test_tasks_points_and_active_days_are_all_kept(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.task(survivor, "a", points=3, offset=0)
    await db.task(survivor, "b")
    await db.task(absorbed, "a", points=5, offset=0)
    await db.task(absorbed, "c", points=1, offset=-1)
    await db.task(absorbed, "d")
    challenge = await db.challenge(absorbed)
    await db.join(challenge, absorbed)
    await db.mark(challenge, absorbed, -2)
    await db.run("INSERT INTO dias_guardados VALUES (:u, :d)", u=absorbed, d=day(-9))

    await db.merge(survivor, absorbed)

    assert await db.totals(survivor) == (5, 3, 9)
    assert await db.active_days(survivor) == {day(0), day(-1), day(-2), day(-9)}


@pytest.mark.parametrize("status_of_survivor", [True, False])
async def test_pause_is_never_undone(db: Database, status_of_survivor: bool) -> None:
    survivor = await db.account(
        phone=uuid4().hex, status="pausado" if status_of_survivor else "ativo"
    )
    absorbed = await db.account(status="ativo" if status_of_survivor else "pausado")

    await db.merge(survivor, absorbed)

    assert await db.value("SELECT status FROM usuarios WHERE id = :u", u=survivor) == "pausado"


async def test_survivor_keeps_its_profile_and_phone(db: Database) -> None:
    phone = uuid4().hex
    survivor = await db.account(phone=phone, name="Zap", timezone="Europe/Lisbon")
    absorbed = await db.account(name="Web", timezone="Asia/Tokyo")

    await db.merge(survivor, absorbed)

    (row,) = await db.rows(
        "SELECT canal, telefone, nome, fuso, horario_checkin, status FROM usuarios WHERE id = :u",
        u=survivor,
    )
    assert row == ("whatsapp", phone, "Zap", "Europe/Lisbon", time(8), "ativo")
    assert await db.value("SELECT count(*) FROM usuarios WHERE id = :u", u=absorbed) == 0


async def test_web_survivor_takes_the_phone_of_the_provisional_row(db: Database) -> None:
    phone = uuid4().hex
    survivor = await db.account(name="Web")
    provisional = await db.account(phone=phone, status="em_cadastro", name="Zap")

    await db.merge(survivor, provisional)

    (row,) = await db.rows(
        "SELECT canal, telefone, nome, status, horario_checkin FROM usuarios WHERE id = :u",
        u=survivor,
    )
    assert row == ("whatsapp", phone, "Web", "ativo", time(8))


async def test_web_survivor_takes_the_checkin_time_of_the_registered_number(db: Database) -> None:
    survivor = await db.account(name="Web")
    absorbed = await db.account(phone=uuid4().hex, name="Zap")
    await db.run("UPDATE usuarios SET horario_checkin = '19:30' WHERE id = :u", u=absorbed)

    await db.merge(survivor, absorbed)

    found = await db.value("SELECT horario_checkin FROM usuarios WHERE id = :u", u=survivor)
    assert found == time(19, 30)


async def test_two_web_accounts_stay_without_checkin(db: Database) -> None:
    survivor = await db.account()
    absorbed = await db.account()

    await db.merge(survivor, absorbed)

    found = await db.value("SELECT horario_checkin FROM usuarios WHERE id = :u", u=survivor)
    assert found is None


async def test_days_are_united(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    insert = (
        "INSERT INTO dias (usuario_id, dia_local, meta, bateria, pontos, na_meta, fechado_em) "
        "VALUES (:u, :d, :goal, :battery, :points, :reached, CAST(:closed AS TIMESTAMPTZ))"
    )
    rows: list[tuple[UUID, int, int, str | None, int, bool, object]] = [
        (survivor, 0, 10, "baixa", 6, False, None),
        (absorbed, 0, 3, "cheia", 5, True, NOW),
        (survivor, -1, 10, None, 4, False, NOW),
        (absorbed, -1, 3, None, 6, False, None),
        (survivor, -2, 10, None, 1, False, None),
        (absorbed, -2, 3, None, 1, False, None),
        (absorbed, -3, 3, "media", 2, False, NOW),
    ]
    for user, offset, goal, battery, points, reached, closed in rows:
        await db.run(
            insert,
            u=user,
            d=day(offset).isoformat(),
            goal=goal,
            battery=battery,
            points=points,
            reached=reached,
            closed=closed,
        )

    await db.merge(survivor, absorbed)

    found = await db.rows(
        "SELECT dia_local, meta, bateria, pontos, na_meta, fechado_em FROM dias "
        "WHERE usuario_id = :u ORDER BY dia_local DESC",
        u=survivor,
    )
    assert found == [
        (day(0).isoformat(), 10, "baixa", 11, True, None),  # uma das duas na meta
        (day(-1).isoformat(), 10, None, 10, True, NOW),  # só a soma alcança a meta
        (day(-2).isoformat(), 10, None, 2, False, None),
        (day(-3).isoformat(), 3, "media", 2, False, NOW),  # só da absorvida: inteiro
    ]


_STREAK = (
    "INSERT INTO sequencias (usuario_id, atual, maior, coringa_usado_semana, resgate_usado_em, "
    "quebrada_em, antes_da_quebra, ultimo_dia) VALUES (:u, :current, :best, :joker, :rescue, "
    ":broken, :previous, :last)"
)


async def test_streaks_are_united(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.run(
        _STREAK,
        u=survivor,
        current=2,
        best=30,
        joker="2026-W52",
        rescue=None,
        broken="2026-12-01",
        previous=8,
        last="2026-12-20",
    )
    await db.run(
        _STREAK,
        u=absorbed,
        current=9,
        best=9,
        joker="2026-W50",
        rescue="2026-11-30",
        broken="2026-12-10",
        previous=3,
        last="2026-12-26",
    )

    await db.merge(survivor, absorbed)

    (row,) = await db.rows(
        "SELECT atual, maior, coringa_usado_semana, resgate_usado_em, quebrada_em, "
        "antes_da_quebra, ultimo_dia FROM sequencias WHERE usuario_id = :u",
        u=survivor,
    )
    assert row == (9, 30, "2026-W52", "2026-11-30", "2026-12-10", 3, "2026-12-26")


async def test_streak_of_the_absorbed_moves_when_the_survivor_has_none(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.run(
        _STREAK,
        u=absorbed,
        current=4,
        best=6,
        joker=None,
        rescue=None,
        broken=None,
        previous=0,
        last=None,
    )

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT atual, maior FROM sequencias WHERE usuario_id = :u", u=survivor
    ) == [(4, 6)]


@pytest.mark.parametrize("survivor_has_one", [True, False])
async def test_nickname(db: Database, survivor_has_one: bool) -> None:
    survivor, absorbed = await _pair(db)
    mine, other = uuid4().hex[:12], uuid4().hex[:12]
    if survivor_has_one:
        await db.nickname(survivor, mine)
    await db.nickname(absorbed, other)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT usuario_id, apelido FROM apelidos WHERE apelido IN (:a, :b)", a=mine, b=other
    ) == [(survivor, mine if survivor_has_one else other)]


async def test_participation_only_of_the_absorbed_keeps_marks_and_presence(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    challenge = await db.challenge(absorbed, goal=9)
    await db.join(challenge, absorbed, EARLIER)
    await db.mark(challenge, absorbed, -1)
    room = await db.room(challenge)
    await db.presence(room, challenge, absorbed, "fiz")

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT usuario_id, entrou_em FROM participacoes WHERE desafio_id = :c", c=challenge
    ) == [(survivor, EARLIER)]
    assert await db.rows(
        "SELECT usuario_id, dia FROM marcacoes WHERE desafio_id = :c", c=challenge
    ) == [(survivor, day(-1))]
    assert await db.rows(
        "SELECT usuario_id, resposta FROM salas_presencas WHERE sessao_id = :s", s=room
    ) == [(survivor, "fiz")]
    assert await db.rows(
        "SELECT dono_id, criador_id, meta FROM desafios WHERE id = :c", c=challenge
    ) == [(survivor, survivor, 9)]


@pytest.mark.parametrize(
    ("survivor_on", "absorbed_on", "kept_on"),
    [(True, True, True), (True, False, False), (False, True, False), (False, False, False)],
)
@pytest.mark.parametrize("has_nickname", [False, True])
async def test_card_consent_needs_both_participations_and_the_same_nickname(
    db: Database, has_nickname: bool, survivor_on: bool, absorbed_on: bool, kept_on: bool
) -> None:
    survivor, absorbed = await _pair(db)
    if has_nickname:
        await db.run(
            "INSERT INTO apelidos (usuario_id, apelido, criado_em) VALUES (:u, :name, now())",
            u=survivor,
            name=f"n{uuid4().hex[:12]}",
        )
    shared = await db.challenge(absorbed)
    only_absorbed = await db.challenge(absorbed)
    await db.join(shared, survivor)
    await db.join(shared, absorbed)
    await db.join(only_absorbed, absorbed)
    consent = (
        "UPDATE participacoes SET aparece_no_cartao = :on WHERE desafio_id = :c AND usuario_id = :u"
    )
    await db.run(consent, on=survivor_on, c=shared, u=survivor)
    await db.run(consent, on=absorbed_on, c=shared, u=absorbed)
    await db.run(consent, on=absorbed_on, c=only_absorbed, u=absorbed)

    await db.merge(survivor, absorbed)

    query = "SELECT aparece_no_cartao FROM participacoes WHERE desafio_id = :c"
    assert await db.rows(query, c=shared) == [(kept_on,)]
    assert await db.rows(query, c=only_absorbed) == [(absorbed_on and not has_nickname,)]


@pytest.mark.parametrize("survivor_joined_first", [True, False])
async def test_same_challenge_and_day_is_one_participation_and_one_point(
    db: Database, survivor_joined_first: bool
) -> None:
    survivor, absorbed = await _pair(db)
    third, fourth, fifth = [await db.account() for _ in range(3)]
    challenge = await db.challenge(absorbed, goal=13)  # 3 participantes em 7 dias
    await db.join(challenge, survivor, EARLIER if survivor_joined_first else NOW)
    await db.join(challenge, absorbed, NOW if survivor_joined_first else EARLIER)
    await db.join(challenge, third)
    kept = await db.mark(challenge, survivor, 0)
    gone = await db.mark(challenge, absorbed, 0)
    other_day = await db.mark(challenge, absorbed, -1)
    for mark, user in ((kept, third), (gone, third), (gone, fourth), (other_day, fifth)):
        await db.clap(mark, user)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT usuario_id, entrou_em FROM participacoes WHERE desafio_id = :c AND usuario_id = :u",
        c=challenge,
        u=survivor,
    ) == [(survivor, EARLIER)]
    assert await db.rows(
        "SELECT id, usuario_id FROM marcacoes WHERE desafio_id = :c ORDER BY dia DESC", c=challenge
    ) == [(kept, survivor), (other_day, survivor)]
    claps = await db.rows(
        "SELECT marcacao_id, usuario_id FROM reacoes WHERE marcacao_id = ANY(:m)",
        m=[kept, gone, other_day],
    )
    assert sorted(claps) == sorted([(kept, third), (kept, fourth), (other_day, fifth)])
    # Meta de 3 participantes vira a de 2.
    assert await db.value("SELECT meta FROM desafios WHERE id = :c", c=challenge) == 9


@pytest.mark.parametrize(
    ("duration", "goal", "lowered"),
    [(7, 9, 5), (7, 5, 5), (7, 42, 38), (21, 26, 13), (21, 126, 114), (7, None, None)],
)
async def test_fixed_goal_loses_one_participant(
    db: Database, duration: int, goal: int | None, lowered: int | None
) -> None:
    survivor, absorbed = await _pair(db)
    challenge = await db.challenge(survivor, goal=goal, duration=duration)
    await db.join(challenge, survivor)
    await db.join(challenge, absorbed)

    await db.merge(survivor, absorbed)

    assert await db.value("SELECT meta FROM desafios WHERE id = :c", c=challenge) == lowered


async def test_nobody_claps_for_themselves_because_of_the_merge(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    challenge = await db.challenge(survivor)
    await db.join(challenge, survivor)
    await db.join(challenge, absorbed)
    of_survivor = await db.mark(challenge, survivor, 0)
    of_absorbed = await db.mark(challenge, absorbed, -1)
    own = await db.mark(challenge, absorbed, -2)
    await db.clap(of_survivor, absorbed)
    await db.clap(of_absorbed, survivor)
    await db.clap(own, absorbed)  # já era autorreação: fica

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT marcacao_id, usuario_id FROM reacoes WHERE marcacao_id = ANY(:m)",
        m=[of_survivor, of_absorbed, own],
    ) == [(own, survivor)]


async def test_claps_given_to_others_move_without_repeating(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    third = await db.account()
    challenge = await db.challenge(third)
    await db.join(challenge, third)
    both = await db.mark(challenge, third, 0)
    only = await db.mark(challenge, third, -1)
    for mark, user in ((both, survivor), (both, absorbed), (only, absorbed)):
        await db.clap(mark, user)

    await db.merge(survivor, absorbed)

    claps = await db.rows(
        "SELECT marcacao_id, usuario_id FROM reacoes WHERE marcacao_id = ANY(:m)", m=[both, only]
    )
    assert sorted(claps) == sorted([(both, survivor), (only, survivor)])
    assert await db.value("SELECT dono_id FROM desafios WHERE id = :c", c=challenge) == third


async def test_room_presences(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    challenge = await db.challenge(survivor)
    await db.join(challenge, survivor)
    await db.join(challenge, absorbed)
    inherits = await db.room(challenge, -1, current=False)
    keeps = await db.room(challenge, -2, current=False)
    only = await db.room(challenge)
    await db.presence(inherits, challenge, survivor)
    await db.presence(inherits, challenge, absorbed, "travei")
    await db.presence(keeps, challenge, survivor, "avancei")
    await db.presence(keeps, challenge, absorbed, "fiz")
    await db.presence(only, challenge, absorbed)

    await db.merge(survivor, absorbed)

    found = await db.rows(
        "SELECT sessao_id, usuario_id, resposta, respondida_em FROM salas_presencas "
        "WHERE desafio_id = :c",
        c=challenge,
    )
    assert sorted(found, key=str) == sorted(
        [
            (inherits, survivor, "travei", NOW),
            (keeps, survivor, "avancei", NOW),
            (only, survivor, None, None),
        ],
        key=str,
    )


async def test_room_notices(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.run("INSERT INTO salas_avisos_ligados VALUES (:u, :now)", u=absorbed, now=NOW)
    sent = "INSERT INTO salas_avisos_enviados VALUES (:u, :d, :at)"
    await db.run(sent, u=survivor, d=TODAY, at=EARLIER)
    await db.run(sent, u=absorbed, d=TODAY, at=NOW)
    await db.run(sent, u=absorbed, d=day(-1), at=NOW)

    await db.merge(survivor, absorbed)

    assert (
        await db.value(
            "SELECT count(*) FROM salas_avisos_ligados WHERE usuario_id = :u", u=survivor
        )
        == 1
    )
    assert await db.rows(
        "SELECT dia, enviado_em FROM salas_avisos_enviados WHERE usuario_id = :u ORDER BY dia DESC",
        u=survivor,
    ) == [(TODAY, EARLIER), (day(-1), NOW)]


async def test_saved_days_and_free_challenge(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    for user, offset in ((survivor, 0), (absorbed, 0), (absorbed, -4)):
        await db.run("INSERT INTO dias_guardados VALUES (:u, :d)", u=user, d=day(offset))
    await db.run("INSERT INTO desafios_gratis VALUES (:u, :at)", u=survivor, at=NOW)
    await db.run("INSERT INTO desafios_gratis VALUES (:u, :at)", u=absorbed, at=EARLIER)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT usuario_id, dia FROM dias_guardados WHERE usuario_id = ANY(:u) ORDER BY dia DESC",
        u=[survivor, absorbed],
    ) == [(survivor, day(0)), (survivor, day(-4))]
    assert await db.rows(
        "SELECT usuario_id, usado_em FROM desafios_gratis WHERE usuario_id = ANY(:u)",
        u=[survivor, absorbed],
    ) == [(survivor, EARLIER)]


async def test_guilds_and_classes_take_one_place_each(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    shared, only = await db.guild(), await db.guild()
    await db.member(shared, survivor, NOW)
    await db.member(shared, absorbed, EARLIER)
    await db.member(only, absorbed)
    enroll = "INSERT INTO inscricoes_turma VALUES (1, :u, :at)"
    await db.run(enroll, u=survivor, at=NOW)
    await db.run(enroll, u=absorbed, at=EARLIER)

    await db.merge(survivor, absorbed)

    members = await db.rows(
        "SELECT guilda_id, usuario_id, entrou_em FROM membros WHERE guilda_id = ANY(:g)",
        g=[shared, only],
    )
    assert sorted(members, key=str) == sorted(
        [(shared, survivor, EARLIER), (only, survivor, NOW)], key=str
    )
    assert await db.rows(
        "SELECT usuario_id, inscrito_em FROM inscricoes_turma WHERE usuario_id = ANY(:u)",
        u=[survivor, absorbed],
    ) == [(survivor, EARLIER)]


async def _queue(db: Database, survivor: UUID, absorbed: UUID) -> list[tuple[object, ...]]:
    return await db.rows(
        "SELECT usuario_id, entrou_em FROM fila_espera WHERE usuario_id = ANY(:u)",
        u=[survivor, absorbed],
    )


_ENTER_QUEUE = "INSERT INTO fila_espera (turma_id, usuario_id, entrou_em) VALUES (1, :u, :at)"
_ENROLL = "INSERT INTO inscricoes_turma VALUES (1, :u, :at)"


async def test_waiting_place_moves(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.run(_ENTER_QUEUE, u=absorbed, at=EARLIER)

    await db.merge(survivor, absorbed)

    assert await _queue(db, survivor, absorbed) == [(survivor, EARLIER)]


async def test_waiting_place_of_the_survivor_wins(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.run(_ENTER_QUEUE, u=absorbed, at=EARLIER)
    await db.run(_ENTER_QUEUE, u=survivor, at=NOW)

    await db.merge(survivor, absorbed)

    assert await _queue(db, survivor, absorbed) == [(survivor, NOW)]


@pytest.mark.parametrize("enrolled", ["survivor", "absorbed"])
async def test_enrolled_person_does_not_wait(db: Database, enrolled: str) -> None:
    survivor, absorbed = await _pair(db)
    inside, waiting = (survivor, absorbed) if enrolled == "survivor" else (absorbed, survivor)
    await db.run(_ENROLL, u=inside, at=NOW)
    await db.run(_ENTER_QUEUE, u=waiting, at=NOW)

    await db.merge(survivor, absorbed)

    assert await _queue(db, survivor, absorbed) == []


@pytest.mark.parametrize("survivor_has_one", [True, False])
async def test_one_invite_code_and_one_muse_link(db: Database, survivor_has_one: bool) -> None:
    survivor, absorbed = await _pair(db)
    mine, other = uuid4().hex[:6], uuid4().hex[:6]
    invite = "INSERT INTO convites VALUES (:code, :u, :now)"
    link = None
    if survivor_has_one:
        await db.run(invite, code=mine, u=survivor, now=NOW)
        link = await db.muse_link(survivor)
    await db.run(invite, code=other, u=absorbed, now=NOW)
    other_link = await db.muse_link(absorbed)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT usuario_id, trim(codigo) FROM convites WHERE codigo IN (:a, :b)", a=mine, b=other
    ) == [(survivor, mine if survivor_has_one else other)]
    assert await db.rows(
        "SELECT l.user_id, l.id, count(t.token_digest) FROM muse_links l "
        "JOIN muse_tokens t ON t.link_id = l.id WHERE l.id = ANY(:ids) GROUP BY 1, 2",
        ids=[link or uuid4(), other_link],
    ) == [(survivor, link if survivor_has_one else other_link, 1)]


_INVITED = "INSERT INTO entradas_convite VALUES (:guest, :host, :at)"


@pytest.mark.parametrize("absorbed_invited", [True, False])
async def test_invite_between_the_two_disappears(db: Database, absorbed_invited: bool) -> None:
    survivor, absorbed = await _pair(db)
    guest, host = (survivor, absorbed) if absorbed_invited else (absorbed, survivor)
    await db.run(_INVITED, guest=guest, host=host, at=NOW)

    await db.merge(survivor, absorbed)

    assert (
        await db.value(
            "SELECT count(*) FROM entradas_convite WHERE convidado_id = ANY(:u) "
            "OR convidante_id = ANY(:u)",
            u=[survivor, absorbed],
        )
        == 0
    )


@pytest.mark.parametrize("survivor_was_invited", [True, False])
async def test_invitations(db: Database, survivor_was_invited: bool) -> None:
    survivor, absorbed = await _pair(db)
    first, second, guest = uuid4(), uuid4(), uuid4()
    if survivor_was_invited:
        await db.run(_INVITED, guest=survivor, host=first, at=NOW)
    await db.run(_INVITED, guest=absorbed, host=second, at=NOW)
    await db.run(_INVITED, guest=guest, host=absorbed, at=NOW)

    await db.merge(survivor, absorbed)

    found = await db.rows(
        "SELECT convidado_id, convidante_id FROM entradas_convite "
        "WHERE convidado_id = ANY(:u) OR convidante_id = ANY(:u)",
        u=[survivor, absorbed, guest],
    )
    host = first if survivor_was_invited else second
    assert sorted(found) == sorted([(survivor, host), (guest, survivor)])


@pytest.mark.parametrize("survivor_has_one", [True, False])
async def test_battery_consent(db: Database, survivor_has_one: bool) -> None:
    survivor, absorbed = await _pair(db)
    insert = "INSERT INTO consentimentos_bateria VALUES (:u, :state, :now)"
    if survivor_has_one:
        await db.run(insert, u=survivor, state="retirado", now=NOW)
    await db.run(insert, u=absorbed, state="aceito", now=NOW)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT usuario_id, estado FROM consentimentos_bateria WHERE usuario_id = ANY(:u)",
        u=[survivor, absorbed],
    ) == [(survivor, "retirado" if survivor_has_one else "aceito")]


async def test_cards_keep_one_per_day(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    insert = (
        "INSERT INTO cards (user_id, challenge_day, tasks_done, days_on_goal, best_streak, "
        "created_at) VALUES (:u, :day, :done, 0, 0, :now)"
    )
    for user, challenge_day, done in ((survivor, 7, 1), (absorbed, 7, 2), (absorbed, 21, 3)):
        await db.run(insert, u=user, day=challenge_day, done=done, now=NOW)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT user_id, challenge_day, tasks_done FROM cards WHERE user_id = ANY(:u) ORDER BY 2",
        u=[survivor, absorbed],
    ) == [(survivor, 7, 1), (survivor, 21, 3)]


async def test_survivor_conversation_and_reminders_are_untouched(db: Database) -> None:
    phone = uuid4().hex
    survivor = await db.account()
    absorbed = await db.account(phone=phone, status="novo")
    await db.personal(survivor)
    await db.personal(absorbed)
    kept = await db.job(survivor)
    kept_by_phone = await db.job(uuid4(), phone=phone)
    dropped = await db.job(absorbed, phone=phone)
    finished = await db.job(absorbed, status="succeeded")

    await db.merge(survivor, absorbed)

    jobs = await db.rows(
        "SELECT id, args->>'usuario_id' IS NULL FROM procrastinate_jobs WHERE id = ANY(:ids)",
        ids=[kept, kept_by_phone, dropped, finished],
    )
    assert sorted(jobs) == [(kept, False), (kept_by_phone, False), (finished, True)]
    for table, column in (
        ("estado_conversa", "usuario_id"),
        ("perguntas", "usuario_id"),
        ("acoes_desfazer", "usuario_id"),
        ("muse_link_codes", "user_id"),
        ("whatsapp_link_attempts", "user_id"),
    ):
        assert await db.rows(
            f"SELECT {column} FROM {table} WHERE {column} = ANY(:u)",  # noqa: S608
            u=[survivor, absorbed],
        ) == [(survivor,)], table
    for table in ("acoes_executadas", "agendamentos"):
        assert (
            await db.value(
                f"SELECT count(*) FROM {table} WHERE strpos(chave, :u) > 0",  # noqa: S608
                u=str(survivor),
            )
            == 1
        ), table


async def test_access_sessions_events_and_pending_messages(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    await db.personal(survivor)
    await db.personal(absorbed)
    email = f"{uuid4().hex}@exemplo.com"
    await db.run(
        "INSERT INTO links_entrada VALUES (:email, :digest, :now, :now)",
        email=email,
        digest=uuid4().hex,
        now=NOW,
    )
    external = uuid4().hex
    await db.run(
        "INSERT INTO mensagens_recebidas VALUES ('whatsapp', :id, :now)", id=external, now=NOW
    )
    await db.run(
        "INSERT INTO mensagens_pendentes (canal, id_externo, remetente, tipo, texto) "
        "VALUES ('whatsapp', :id, 'alguem', 'texto', 'oi')",
        id=external,
    )

    await db.merge(survivor, absorbed)

    for table in ("acessos", "sessoes_web", "eventos"):
        assert (
            await db.value(
                f"SELECT count(*) FROM {table} WHERE usuario_id = :u",  # noqa: S608
                u=survivor,
            )
            == 2
        ), table
    assert await db.value("SELECT count(*) FROM links_entrada WHERE email = :e", e=email) == 1
    assert (
        await db.value(
            "SELECT count(*) FROM mensagens_pendentes WHERE id_externo = :id", id=external
        )
        == 1
    )


async def test_link_codes_of_both_are_spent(db: Database) -> None:
    survivor, absorbed = await _pair(db)
    third, stranger = await db.account(), await db.account(phone=uuid4().hex)
    insert = "INSERT INTO whatsapp_link_codes VALUES (:u, :digest, 'waiting_web', :phone, :now)"
    await db.run(insert, u=absorbed, digest=uuid4().hex, phone=survivor, now=NOW)
    await db.run(insert, u=third, digest=uuid4().hex, phone=stranger, now=NOW)

    await db.merge(survivor, absorbed)

    assert await db.rows(
        "SELECT user_id FROM whatsapp_link_codes WHERE user_id = ANY(:u)",
        u=[survivor, absorbed, third],
    ) == [(third,)]


async def test_error_midway_undoes_everything(
    db: Database, monkeypatch: pytest.MonkeyPatch
) -> None:
    survivor, absorbed = await _pair(db)
    third = await db.account()
    await db.everything(survivor, absorbed)
    await db.everything(absorbed, third)
    before = await db.references(survivor), await db.references(absorbed)
    goals = "SELECT id, meta, dono_id FROM desafios WHERE dono_id = ANY(:u) ORDER BY id"
    challenges = await db.rows(goals, u=[survivor, absorbed])
    # Falha na última etapa, com quase tudo já movido.
    monkeypatch.setattr(account_merge, "_DELETE_ACCOUNT", text("SELECT 1 / 0"))

    savepoint = await db.session.begin_nested()
    with pytest.raises(Exception, match="division by zero"):
        await db.merge(survivor, absorbed)
    await savepoint.rollback()

    assert (await db.references(survivor), await db.references(absorbed)) == before
    assert await db.rows(goals, u=[survivor, absorbed]) == challenges


async def test_refuses_the_same_or_a_missing_account(db: Database) -> None:
    survivor = await db.account()
    await db.task(survivor, "fica")
    merger = SqlAccountMerge(db.session)

    for absorbed in (survivor, uuid4()):
        with pytest.raises(ValueError, match="conta"):
            await merger.merge(UsuarioId(survivor), UsuarioId(absorbed), NOW)

    assert not await merger.lock_accounts(UsuarioId(survivor), UsuarioId(uuid4()))
    assert await db.totals(survivor) == (1, 0, 0)


async def test_charges_follow_the_survivor(db: Database) -> None:
    survivor, absorbed = await db.account(phone=uuid4().hex), await db.account()
    challenge = await db.challenge(absorbed)
    await db.charge(challenge, absorbed)

    await db.merge(survivor, absorbed)

    owners = await db.rows("SELECT usuario_id FROM cobrancas WHERE desafio_id = :c", c=challenge)
    assert owners == [(survivor,)]


@pytest.mark.parametrize(("mine", "other", "kept"), [(None, 8, 8), (5, 8, 5), (5, None, 5)])
async def test_daily_goal_of_the_survivor_wins(
    db: Database, mine: int | None, other: int | None, kept: int
) -> None:
    survivor, absorbed = await _pair(db)
    for user, goal in ((survivor, mine), (absorbed, other)):
        await db.run("UPDATE usuarios SET meta_diaria = :g WHERE id = :u", g=goal, u=user)

    await db.merge(survivor, absorbed)

    assert await db.value("SELECT meta_diaria FROM usuarios WHERE id = :u", u=survivor) == kept


@pytest.mark.parametrize("survivor_has_version", [True, False])
async def test_versioned_consent_is_not_lost(db: Database, survivor_has_version: bool) -> None:
    survivor, absorbed = await _pair(db)
    record = "UPDATE usuarios SET termo_versao = :v WHERE id = :u"
    await db.run(record, v="web", u=absorbed)
    if survivor_has_version:
        await db.run(record, v="zap", u=survivor)

    await db.merge(survivor, absorbed)

    kept = await db.value("SELECT termo_versao FROM usuarios WHERE id = :u", u=survivor)
    assert kept == ("zap" if survivor_has_version else "web")


@pytest.mark.parametrize(
    ("kept", "gone", "expected"),
    [(time(19), time(21), time(19)), (None, time(21), time(21))],
)
async def test_summary_choice_survives_the_merge(
    db: Database, kept: time | None, gone: time, expected: time
) -> None:
    survivor, absorbed = await _pair(db)
    statement = (
        "UPDATE usuarios SET resumo_noturno = :on, resumo_horario = :at, "
        "resumo_perguntado_em = :asked, resumo_ultimo_dia = :last WHERE id = :u"
    )
    await db.run(statement, on=True, at=kept, asked=NOW, last=day(-1), u=survivor)
    await db.run(statement, on=False, at=gone, asked=EARLIER, last=TODAY, u=absorbed)

    await db.merge(survivor, absorbed)

    (row,) = await db.rows(
        "SELECT resumo_noturno, resumo_horario, resumo_perguntado_em, resumo_ultimo_dia "
        "FROM usuarios WHERE id = :u",
        u=survivor,
    )
    assert row == (False, expected, EARLIER, TODAY)
