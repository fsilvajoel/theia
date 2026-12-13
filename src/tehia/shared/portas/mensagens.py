from typing import Protocol

from tehia.shared.portas.canal import MensagemRecebida

# Voto de enquete guardado como pendente: ``texto`` leva só o número da opção.
TIPO_VOTO = "voto"


class MensagensRecebidasPort(Protocol):
    async def registrar(self, mensagem: MensagemRecebida) -> bool: ...

    async def buscar_pendente(self, id_externo: str) -> MensagemRecebida | None: ...

    async def concluir(self, id_externo: str) -> None: ...
