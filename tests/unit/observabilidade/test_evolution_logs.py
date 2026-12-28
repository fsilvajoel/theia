"""A Evolution dos dois Composes não pode imprimir telefone nem conteúdo."""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("name", ["docker-compose.yml", "docker-compose.prod.yml"])
def test_evolution_logs_errors_only_and_drops_raw_prints(name: str) -> None:
    path = ROOT / name
    if not path.exists():  # a cópia da suíte de integração não leva os arquivos de contêiner
        pytest.skip(name)
    content = path.read_text()
    assert "LOG_LEVEL: ERROR\n" in content
    assert "LOG_BAILEYS: error\n" in content
    assert "console.log=(...a)=>a[0]==='[Evolution%20API]'" in content
