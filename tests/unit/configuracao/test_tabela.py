import threading
from datetime import UTC, datetime

import pytest
from pydantic import SecretStr

from tehia.adaptadores.configuracao.adaptador import ConfiguracaoTabela
from tehia.adaptadores.configuracao.armazenamento import ValorConfiguracao


class _Settings:
    padrao = "do-ambiente"


class _Armazenamento:
    def __init__(self) -> None:
        self.dados: dict[str, str] = {}
        self.leituras = 0
        self.falha = False

    def ler(self, chave: str) -> ValorConfiguracao | None:
        self.leituras += 1
        if self.falha:
            raise RuntimeError("banco fora")
        valor = self.dados.get(chave)
        if valor is None:
            return None
        return ValorConfiguracao(valor, datetime(2027, 1, 1, tzinfo=UTC))

    def gravar(self, chave: str, valor: str, *, autor: str = "") -> ValorConfiguracao:
        self.dados[chave] = valor
        return ValorConfiguracao(valor, datetime(2027, 1, 1, tzinfo=UTC))


class _Relogio:
    def __init__(self) -> None:
        self.agora = 1000.0

    def __call__(self) -> float:
        return self.agora


def _montar() -> tuple[ConfiguracaoTabela, _Armazenamento, _Relogio]:
    arm, rel = _Armazenamento(), _Relogio()
    return ConfiguracaoTabela(_Settings(), arm, ttl=45.0, relogio=rel), arm, rel


def test_le_do_banco_e_usa_cache_ate_o_ttl() -> None:
    cfg, arm, rel = _montar()
    arm.dados["k"] = "a"
    assert cfg.get("k") == "a"
    arm.dados["k"] = "b"
    rel.agora += 44
    assert cfg.get("k") == "a"
    assert arm.leituras == 1
    rel.agora += 2
    assert cfg.get("k") == "b"


def test_cai_para_o_ambiente_quando_ausente_no_banco() -> None:
    cfg, _, _ = _montar()
    assert cfg.get("padrao") == "do-ambiente"
    assert cfg.get("inexistente") is None


def test_banco_fora_usa_ultimo_cache_e_sem_cache_usa_ambiente() -> None:
    cfg, arm, rel = _montar()
    arm.dados["k"] = "a"
    assert cfg.get("k") == "a"
    arm.falha = True
    rel.agora += 100
    assert cfg.get("k") == "a"
    assert cfg.get("padrao") == "do-ambiente"


def test_set_grava_e_atualiza_o_cache() -> None:
    cfg, arm, _ = _montar()
    cfg.set("k", "novo")
    assert arm.dados["k"] == "novo"
    assert cfg.get("k") == "novo"
    assert arm.leituras == 0


def test_get_secret_embrulha_o_valor() -> None:
    cfg, arm, _ = _montar()
    arm.dados["k"] = "s"
    segredo = cfg.get_secret("k")
    assert isinstance(segredo, SecretStr)
    assert segredo.get_secret_value() == "s"


class _ArmazenamentoComThread(_Armazenamento):
    def __init__(self) -> None:
        super().__init__()
        self.threads: list[int] = []

    def ler(self, chave: str) -> ValorConfiguracao | None:
        self.threads.append(threading.get_ident())
        return super().ler(chave)


@pytest.mark.asyncio
async def test_atualiza_as_chaves_vencidas_fora_do_laco() -> None:
    arm, rel = _ArmazenamentoComThread(), _Relogio()
    cfg = ConfiguracaoTabela(_Settings(), arm, ttl=45.0, relogio=rel)
    arm.dados["k"] = "a"
    cfg.get("k")
    arm.dados["k"] = "b"
    arm.threads.clear()

    await cfg.atualizar_vencidas()
    assert arm.threads == []  # ainda válida: nada a reler

    rel.agora += 40  # vence durante o job
    await cfg.atualizar_vencidas()
    assert len(arm.threads) == 1
    assert arm.threads[0] != threading.get_ident()
    rel.agora += 20
    assert cfg.get("k") == "b"
    assert arm.leituras == 2


@pytest.mark.asyncio
async def test_atualizacao_com_banco_fora_mantem_o_cache() -> None:
    cfg, arm, rel = _montar()
    arm.dados["k"] = "a"
    cfg.get("k")
    arm.falha = True
    rel.agora += 100

    await cfg.atualizar_vencidas()

    assert cfg.get("k") == "a"
