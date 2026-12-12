from typing import ClassVar

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, Pausar
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.resultado import Ok, Resultado


class FluxoPausar(FluxoPorPassos):
    """PAUSAR: muda o status para pausado e confirma.

    Os lembretes pendentes não são cancelados aqui: a fila (frente 3)
    consulta o status antes de enviar. Pausar de novo só avisa.
    """

    nome: ClassVar[str] = "pausar"
    passos: ClassVar[dict[str, str]] = {}

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if contexto.usuario.status in ("novo", "em_cadastro"):
            return Ok([EnviarTexto(ChaveTexto("comandos.pausar.sem_cadastro"))])
        if contexto.usuario.status == "pausado":
            return Ok([EnviarTexto(ChaveTexto("comandos.pausar.ja_pausado"))])
        return Ok(
            [
                Pausar(motivo="pedido"),
                EnviarTexto(ChaveTexto("comandos.pausar.confirmacao")),
            ]
        )
