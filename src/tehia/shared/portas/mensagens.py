from typing import Protocol

from tehia.shared.portas.canal import MensagemRecebida


class MensagensRecebidasPort(Protocol):
    async def registrar(self, mensagem: MensagemRecebida) -> bool: ...

    async def buscar_pendente(self, id_externo: str) -> MensagemRecebida | None: ...

    async def concluir(self, id_externo: str) -> None: ...
