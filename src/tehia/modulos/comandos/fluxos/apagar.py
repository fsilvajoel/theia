from collections.abc import Awaitable, Callable, Mapping
from datetime import timedelta
from typing import ClassVar, Final

from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    EsquecerUsuario,
    LimparEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

ApagarDadosUsuario = Callable[[UsuarioId], Awaitable[Resultado[None, list[Erro]]]]

_PERGUNTA = ChaveTexto("comandos.apagar.pergunta")
_OPCAO_APAGAR = ChaveTexto("comandos.apagar.opcao_apagar")
_OPCAO_CANCELAR = ChaveTexto("comandos.apagar.opcao_cancelar")
_CONCLUIDO = ChaveTexto("comandos.apagar.concluido")
_CANCELADO = ChaveTexto("comandos.apagar.cancelado")
_VALIDADE: Final = timedelta(hours=1)


class FluxoApagar(FluxoPorPassos):
    """APAGAR: pede confirmação e, só com "1", apaga os dados do usuário.

    A exclusão das linhas é um caso de uso do módulo de usuários, injetado;
    aqui só se avisa o motor para não gravar mais nada desta pessoa.
    """

    nome: ClassVar[str] = "apagar"
    passos: ClassVar[Mapping[str, str]] = {"confirmacao": "_passo_confirmacao"}

    def __init__(self, apagar: ApagarDadosUsuario) -> None:
        self._apagar = apagar

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok(self._pedir_confirmacao(contexto))

    def _pedir_confirmacao(self, contexto: Contexto) -> list[Acao]:
        return [
            self.perguntar(_PERGUNTA, (_OPCAO_APAGAR, _OPCAO_CANCELAR), contexto, _VALIDADE),
            self.salvar("confirmacao", {}),
        ]

    async def _passo_confirmacao(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        escolha = _escolha(entrada)
        if escolha == "2":
            return Ok([EnviarTexto(_CANCELADO), LimparEstado()])
        if escolha != "1":
            return Ok(self._pedir_confirmacao(contexto))
        resultado = await self._apagar(contexto.usuario.id)
        if isinstance(resultado, Err):
            return resultado
        return Ok([EsquecerUsuario(), LimparEstado(), EnviarTexto(_CONCLUIDO)])


def _escolha(entrada: Entrada) -> str | None:
    if isinstance(entrada, RespostaOpcao):
        candidatos: tuple[str, ...] = (entrada.opcao_id.strip(), entrada.texto.strip())
    elif isinstance(entrada, MensagemRecebida):
        candidatos = (entrada.texto.strip(),)
    else:
        return None
    for candidato in candidatos:
        if candidato in {"1", "2"}:
            return candidato
    return None
