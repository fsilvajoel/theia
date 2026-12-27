"""Healthcheck leve do worker: confere o heartbeat do Procrastinate no banco.

Não importa a aplicação (o ``procrastinate healthchecks`` importa tudo e estourava
o timeout de 5 s do Docker). O worker atualiza ``procrastinate_workers.last_heartbeat``
a cada 10 s dentro do próprio laço asyncio; laço travado = heartbeat velho.
"""

import os
import sys

import psycopg

IDADE_MAXIMA_SEGUNDOS = 60

_CONSULTA = (
    "SELECT EXISTS (SELECT 1 FROM procrastinate_workers "
    "WHERE last_heartbeat > now() - make_interval(secs => %s))"
)


def conninfo(database_url: str) -> str:
    """Converte postgresql+psycopg:// para postgresql:// para o psycopg."""
    return database_url.replace("postgresql+psycopg://", "postgresql://", 1)


def worker_vivo(database_url: str, idade_maxima: float = IDADE_MAXIMA_SEGUNDOS) -> bool:
    """True se algum worker bateu o heartbeat dentro da janela."""
    with psycopg.connect(conninfo(database_url), connect_timeout=3) as conexao:
        linha = conexao.execute(_CONSULTA, (idade_maxima,)).fetchone()
    return bool(linha and linha[0])


def main() -> int:
    try:
        return 0 if worker_vivo(os.environ["DATABASE_URL"]) else 1
    except Exception:  # noqa: BLE001 - qualquer falha = não saudável; sem vazar a URL
        return 1


if __name__ == "__main__":
    sys.exit(main())
