from dataclasses import dataclass, field

from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.mensagens import MensagensRecebidasPort


@dataclass
class FakeMensagensRecebidas(MensagensRecebidasPort):
    conhecidas: set[tuple[str, str]] = field(default_factory=set)
    pendentes: dict[tuple[str, str], MensagemRecebida] = field(default_factory=dict)

    async def registrar(self, mensagem: MensagemRecebida) -> bool:
        chave = (mensagem.canal, mensagem.id_externo)
        if chave in self.conhecidas:
            return chave in self.pendentes
        self.conhecidas.add(chave)
        self.pendentes[chave] = mensagem
        return True

    async def buscar_pendente(self, id_externo: str) -> MensagemRecebida | None:
        return self.pendentes.get(("evolution", id_externo))

    async def concluir(self, id_externo: str) -> None:
        self.pendentes.pop(("evolution", id_externo), None)
