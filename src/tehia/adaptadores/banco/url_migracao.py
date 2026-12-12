"""URL do banco para o Alembic: a mesma ``DATABASE_URL`` da aplicação."""

_DRIVER = "postgresql+psycopg://"
_SEM_DRIVER = ("postgresql://", "postgres://")


def url_para_alembic(database_url: str | None, padrao: str | None) -> str:
    """``DATABASE_URL`` quando definida; senão o ``sqlalchemy.url`` do alembic.ini.

    As settings já usam ``postgresql+psycopg://``; URL sem driver ganha o psycopg.
    """
    url = (database_url or "").strip() or (padrao or "").strip()
    if not url:
        raise RuntimeError("defina DATABASE_URL ou sqlalchemy.url no alembic.ini")
    for prefixo in _SEM_DRIVER:
        if url.startswith(prefixo):
            return _DRIVER + url.removeprefix(prefixo)
    return url
