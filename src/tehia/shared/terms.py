"""Versão do termo de uso que está sendo aceito.

É a linha "Versão:" de ``docs/legal/termo-de-uso.md`` (o teste compara as duas). Mudou o
texto do termo de forma que importe? Mude as duas. Quem aceitou antes do registro de versão
fica com a coluna vazia e continua usando normalmente.
"""

from typing import Final

TERMS_VERSION: Final = "2026-12-28"
