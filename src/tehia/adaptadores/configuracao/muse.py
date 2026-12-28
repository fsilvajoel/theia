"""Configuração do conector do Muse já validada, derivada de ``Settings``."""

from dataclasses import dataclass, field

from pydantic import AnyHttpUrl

from tehia.settings import Settings


@dataclass(frozen=True, slots=True)
class MuseConfig:
    base_url: str
    """Origem pública, normalizada (minúsculas, sem porta padrão) e sem barra no fim."""
    secret: str = field(repr=False)
    redirect_uris: frozenset[str] = frozenset()
    """Comparação exata; vazia recusa todos."""
    client_id: str | None = None
    client_secret: str | None = field(default=None, repr=False)

    @property
    def issuer_url(self) -> str:
        return f"{self.base_url}/muse"

    @property
    def mcp_url(self) -> str:
        """Endereço do conector e público (``resource``) de todo token."""
        return f"{self.base_url}/muse/mcp"


def muse_config(settings: Settings) -> MuseConfig | None:
    """``None`` com a flag desligada."""
    if not settings.MUSE_ATIVO or settings.MUSE_SEGREDO is None:
        return None
    client_secret = settings.MUSE_OAUTH_CLIENT_SECRET
    return MuseConfig(
        base_url=str(AnyHttpUrl(settings.MUSE_URL_BASE.strip())).rstrip("/"),
        secret=settings.MUSE_SEGREDO.get_secret_value(),
        redirect_uris=frozenset(
            uri.strip() for uri in settings.MUSE_OAUTH_REDIRECT_URIS.split(",") if uri.strip()
        ),
        client_id=settings.MUSE_OAUTH_CLIENT_ID.strip() or None,
        client_secret=client_secret.get_secret_value() if client_secret is not None else None,
    )
