from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Erro:
    codigo: str
    mensagem: str
