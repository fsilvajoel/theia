from datetime import datetime

from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao


class FakeRegistroExecucao(RegistroExecucao):
    """Registro idempotente das ações em memória, para testes."""

    def __init__(self) -> None:
        self.marcadas: dict[str, datetime] = {}

    @property
    def chaves(self) -> frozenset[str]:
        return frozenset(self.marcadas)

    async def marcar(self, chave: str, agora: datetime) -> bool:
        if chave in self.marcadas:
            return False
        self.marcadas[chave] = agora
        return True

    async def desmarcar(self, chave: str) -> None:
        self.marcadas.pop(chave, None)
