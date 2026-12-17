"""Testes unitários do domínio da bateria do dia."""

from datetime import UTC, date, datetime, timedelta

import pytest

from tehia.adaptadores.configuracao.settings import ConfiguracaoSettings
from tehia.modulos.pontuacao.dominio.bateria import (
    ESCOPO_EXCLUSAO_BATERIA,
    ConsentimentoBateria,
    can_delete_battery,
    parse_closing_date,
    pode_coletar_bateria,
)
from tehia.settings import Settings


def _hoje_utc() -> date:
    return datetime.now(UTC).date()


class TestConsentimentoBateria:
    """Testes do enum de consentimento."""

    def test_tres_estados_existem(self) -> None:
        assert ConsentimentoBateria.AUSENTE.value == "ausente"
        assert ConsentimentoBateria.ACEITO.value == "aceito"
        assert ConsentimentoBateria.RETIRADO.value == "retirado"


class TestEscopoExclusao:
    """Testes da constante de escopo de exclusão."""

    def test_escopo_contem_dias_bateria(self) -> None:
        assert ESCOPO_EXCLUSAO_BATERIA == ("dias.bateria",)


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

    @pytest.fixture
    def hoje(self) -> date:
        return _hoje_utc()

    @pytest.fixture
    def amanha(self) -> date:
        return _hoje_utc() + timedelta(days=1)

    @pytest.fixture
    def ontem(self) -> date:
        return _hoje_utc() - timedelta(days=1)

    @pytest.fixture
    def encerramento_valido(self, amanha: date) -> str:
        return amanha.isoformat()

    @pytest.fixture
    def encerramento_invalido(self) -> str:
        return "data-invalida"

    @pytest.fixture
    def encerramento_passado(self, ontem: date) -> str:
        return ontem.isoformat()

    @pytest.fixture
    def encerramento_hoje(self, hoje: date) -> str:
        return hoje.isoformat()

    def test_flag_desligada_bloqueia(self, encerramento_valido: str, hoje: date) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=False,
                encerramento=encerramento_valido,
                hoje=hoje,
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is False
        )

    def test_data_ausente_bloqueia(self, hoje: date) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=None,
                hoje=hoje,
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is False
        )

    def test_data_invalida_bloqueia(self, hoje: date, encerramento_invalido: str) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=encerramento_invalido,
                hoje=hoje,
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is False
        )

    def test_data_passada_bloqueia(self, hoje: date, encerramento_passado: str) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=encerramento_passado,
                hoje=hoje,
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is False
        )

    def test_data_igual_a_hoje_bloqueia(self, hoje: date, encerramento_hoje: str) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=encerramento_hoje,
                hoje=hoje,
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is False
        )

    def test_consentimento_ausente_bloqueia(self, encerramento_valido: str, hoje: date) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=encerramento_valido,
                hoje=hoje,
                consentimento=ConsentimentoBateria.AUSENTE,
            )
            is False
        )

    def test_consentimento_retirado_bloqueia(self, encerramento_valido: str, hoje: date) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=encerramento_valido,
                hoje=hoje,
                consentimento=ConsentimentoBateria.RETIRADO,
            )
            is False
        )

    def test_tudo_valido_permite(self, encerramento_valido: str, hoje: date) -> None:
        assert (
            pode_coletar_bateria(
                flag_ativa=True,
                encerramento=encerramento_valido,
                hoje=hoje,
                consentimento=ConsentimentoBateria.ACEITO,
            )
            is True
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

    def test_bateria_ativa_false_quando_flag_desligada(self) -> None:
        settings = self._settings_base(BATERIA_ATIVA=False, BATERIA_ENCERRAMENTO="")
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_ativa") == "false"

    def test_bateria_ativa_false_quando_data_ausente(self) -> None:
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO="")
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_ativa") == "false"

    def test_bateria_ativa_false_quando_data_invalida(self) -> None:
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO="invalido")
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_ativa") == "false"

    def test_bateria_ativa_false_quando_data_passada(self) -> None:
        ontem = (_hoje_utc() - timedelta(days=1)).isoformat()
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO=ontem)
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_ativa") == "false"

    def test_bateria_ativa_false_quando_data_igual_hoje(self) -> None:
        hoje = _hoje_utc().isoformat()
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO=hoje)
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_ativa") == "false"

    def test_bateria_ativa_true_quando_tudo_valido(self) -> None:
        amanha = (_hoje_utc() + timedelta(days=1)).isoformat()
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO=amanha)
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_ativa") == "true"

    def test_bateria_encerramento_retorna_iso_quando_valido(self) -> None:
        amanha = (_hoje_utc() + timedelta(days=1)).isoformat()
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO=amanha)
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_encerramento") == amanha

    def test_bateria_encerramento_retorna_none_quando_vazio(self) -> None:
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO="")
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_encerramento") is None

    def test_bateria_encerramento_retorna_none_quando_invalido(self) -> None:
        settings = self._settings_base(BATERIA_ATIVA=True, BATERIA_ENCERRAMENTO="invalido")
        config = ConfiguracaoSettings(settings)
        assert config.get("bateria_encerramento") is None
