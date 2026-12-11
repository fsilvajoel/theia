from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ValorObjeto:
    """Classe base para objetos de valor de domínio."""
