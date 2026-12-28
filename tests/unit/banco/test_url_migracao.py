"""O Alembic migra o banco de DATABASE_URL; o alembic.ini só vale sem a variável."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tehia.adaptadores.banco.url_migracao import url_para_alembic

RAIZ = Path(__file__).resolve().parents[3]
PADRAO = "postgresql+psycopg://tehia:tehia@localhost:5433/tehia"


def test_sem_database_url_usa_o_alembic_ini() -> None:
    assert url_para_alembic(None, PADRAO) == PADRAO
    assert url_para_alembic("  ", PADRAO) == PADRAO


def test_database_url_no_formato_das_settings_passa_igual() -> None:
    url = "postgresql+psycopg://u:s@postgres:5432/tehia"
    assert url_para_alembic(url, PADRAO) == url


@pytest.mark.parametrize("esquema", ["postgresql", "postgres"])
def test_database_url_sem_driver_ganha_o_psycopg(esquema: str) -> None:
    url = f"{esquema}://u:s@postgres:5432/tehia"
    assert url_para_alembic(url, PADRAO) == "postgresql+psycopg://u:s@postgres:5432/tehia"


def test_sem_nenhuma_url_falha() -> None:
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        url_para_alembic(None, None)


def test_alembic_conecta_no_banco_de_database_url() -> None:
    """O driver inexistente faz o erro provar que o env.py usou a variável, não o ini."""
    ambiente = {
        **os.environ,
        "DATABASE_URL": "postgresql+driver_da_variavel://tehia:tehia@127.0.0.1:1/banco",
    }
    resultado = subprocess.run(  # noqa: S603
        [sys.executable, "-m", "alembic", "current"],
        cwd=RAIZ,
        env=ambiente,
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert resultado.returncode != 0
    # A saída só mostra o tipo do erro: o driver inexistente só existe na variável.
    assert "NoSuchModuleError" in resultado.stdout
