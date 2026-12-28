"""Resumo do fim do dia no jogo único."""

from datetime import date, timedelta

from tehia.apps.worker.daily_summary import GroupLine, SummaryData, build_summary
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.resultado import Ok
from tehia.shared.streak import Streak

DAY = date(2027, 1, 4)


def _text(key: str, **variables: str) -> str:
    rendered = Textos.carregar().renderizar(ChaveTexto(key), variables)
    assert isinstance(rendered, Ok)
    return rendered.valor


def _data(**changes: object) -> SummaryData:
    base = SummaryData(
        day=DAY,
        active=frozenset({DAY - timedelta(days=1), DAY}),
        streak=Streak(current=2),
        points=9,
        pending=["ligar para o banco"],
        group=GroupLine(topic="leitura", total=23, goal=63),
    )
    return SummaryData(**{**base.__dict__, **changes}) if changes else base


def test_full_summary() -> None:
    assert build_summary(Textos.carregar(), _data()) == "\n".join(
        [
            _text("resumo_dia.contou_pontos", pontos="9", sequencia="2"),
            _text("pontuacao.resumo.para_amanha", tarefas="ligar para o banco"),
            _text("resumo_dia.turma", assunto="Leitura", total="23", meta="63"),
            _text("resumo_dia.saida"),
        ]
    )


def test_day_with_nothing_done_sends_nothing() -> None:
    assert build_summary(Textos.carregar(), _data(active=frozenset())) is None


def test_challenge_mark_without_points_and_without_extras() -> None:
    text = build_summary(Textos.carregar(), _data(points=0, pending=[], group=None))
    assert text == "\n".join([_text("resumo_dia.contou", sequencia="2"), _text("resumo_dia.saida")])


def test_tells_when_the_rescue_or_the_joker_was_used() -> None:
    rescued = build_summary(Textos.carregar(), _data(streak=Streak(current=5, rescued_today=True)))
    held = build_summary(Textos.carregar(), _data(streak=Streak(current=5, joker_held=True)))
    assert rescued is not None
    assert held is not None
    assert _text("jogo_unico.resgate_feito", sequencia="5") in rescued
    assert _text("resumo_dia.aviso_coringa") in held
