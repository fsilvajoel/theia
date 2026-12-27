"""Testes unitários do domínio da bateria do dia."""

from datetime import UTC, date, datetime, timedelta

import pytest

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.modulos.pontuacao.dominio.bateria import (
    ConsentimentoBateria,
    can_delete_battery,
    parse_closing_date,
    pode_coletar_bateria,
)
from tehia.settings import Settings


def _hoje_utc() -> date:
    return datetime.now(UTC).date()


class TestCanDeleteBattery:
    """Gate do job de eliminação, lido da configuração."""

    @pytest.mark.parametrize("raw", [None, "", "   ", "invalido", "2026-13-01"])
    def test_missing_or_invalid_date_blocks(self, raw: str | None) -> None:
        assert can_delete_battery(parse_closing_date(raw), date(2099, 1, 1)) is False

    @pytest.mark.parametrize(
        ("today", "expected"),
        [(date(2027, 1, 30), False), (date(2027, 1, 31), True), (date(2027, 2, 1), True)],
    )
    def test_allows_from_closing_date_on(self, today: date, expected: bool) -> None:
        assert can_delete_battery(parse_closing_date(" 2027-01-31 "), today) is expected


class TestPodeColetarBateria:
    """Testes da função pura pode_coletar_bateria."""

    @pytest.mark.parametrize(
        ("flag_ativa", "deslocamento_dias", "consentimento", "esperado"),
        [
            (False, 1, ConsentimentoBateria.ACEITO, False),
            (True, None, ConsentimentoBateria.ACEITO, False),
            (True, -1, ConsentimentoBateria.ACEITO, False),
            (True, 0, ConsentimentoBateria.ACEITO, False),
            (True, 1, ConsentimentoBateria.AUSENTE, False),
            (True, 1, ConsentimentoBateria.RETIRADO, False),
            (True, 1, ConsentimentoBateria.ACEITO, True),
        ],
    )
    def test_gate_de_coleta(
        self,
        flag_ativa: bool,
        deslocamento_dias: int | None,
        consentimento: ConsentimentoBateria,
        esperado: bool,
    ) -> None:
        hoje = _hoje_utc()
        encerramento = (
            None
            if deslocamento_dias is None
            else (hoje + timedelta(days=deslocamento_dias)).isoformat()
        )
        assert (
            pode_coletar_bateria(
                flag_ativa=flag_ativa,
                encerramento=encerramento,
                hoje=hoje,
                consentimento=consentimento,
            )
            is esperado
        )

    def test_data_invalida_bloqueia(self) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento="data-invalida",
                hoje=_hoje_utc(),
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is False
        )


class TestConfiguracaoSettingsBateria:
    """Testes de integração da ConfiguracaoSettings com a bateria."""

    def _settings_base(self, **overrides: str | bool) -> Settings:
        base: dict[str, str | bool] = {
            "DATABASE_URL": "postgresql+psycopg://localhost:5433/tehia",
            "EVOLUTION_API_KEY": "x",
            "WEBHOOK_APIKEY": "x",
            "CHAVE_MESTRA": "x",
        }
        base.update(overrides)
        return Settings(**base)  # type: ignore[arg-type]

    @pytest.mark.parametrize(
        ("ativa", "deslocamento_dias", "esperado"),
        [
            (False, None, "false"),
            (True, None, "false"),
            (True, "invalido", "false"),
            (True, -1, "false"),
            (True, 0, "false"),
            (True, 1, "true"),
        ],
    )
    def test_bateria_ativa(
        self, ativa: bool, deslocamento_dias: int | str | None, esperado: str
    ) -> None:
        if deslocamento_dias is None:
            encerramento = ""
        elif isinstance(deslocamento_dias, str):
            encerramento = deslocamento_dias
        else:
            encerramento = (_hoje_utc() + timedelta(days=deslocamento_dias)).isoformat()
        settings = self._settings_base(BATERIA_ATIVA=ativa, BATERIA_ENCERRAMENTO=encerramento)
        assert ConfiguracaoSettings(settings).get("bateria_ativa") == esperado

    @pytest.mark.parametrize("encerramento", ["", "invalido", "VALIDO"])
    def test_bateria_encerramento(self, encerramento: str) -> None:
        if encerramento == "VALIDO":
            encerramento = (_hoje_utc() + timedelta(days=1)).isoformat()
            esperado: str | None = encerramento
        else:
            esperado = None
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO=encerramento)
        assert ConfiguracaoSettings(settings).get("bateria_encerramento") == esperado
