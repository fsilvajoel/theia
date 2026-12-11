from collections.abc import Awaitable, Callable, Mapping
from datetime import timedelta
from typing import ClassVar

from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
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

CriarNota = Callable[[UsuarioId, str], Awaitable[Resultado[None, list[Erro]]]]

_PERGUNTA_NOTA = ChaveTexto("referencia.pergunta_nota")
_OPCAO_SIM = ChaveTexto("referencia.opcao_sim")
_OPCAO_NAO = ChaveTexto("referencia.opcao_nao")
_PEDIR_NOTA = ChaveTexto("referencia.pedir_nota")
_CANCELADO = ChaveTexto("referencia.cancelado")
_NOTA_CRIADA = ChaveTexto("referencia.nota_criada")
_VALIDADE_PERGUNTA = timedelta(hours=1)


class FluxoNotaRapida(FluxoPorPassos):
    """Fluxo de referência: pergunta se a pessoa quer anotar algo."""

    nome: ClassVar[str] = "nota_rapida"
    passos: ClassVar[Mapping[str, str]] = {
        "escolha": "_passo_escolha",
        "nota": "_passo_nota",
    }

    def __init__(self, criar_nota: CriarNota) -> None:
        self._criar_nota = criar_nota

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok(
            [
                self.perguntar(
                    chave=_PERGUNTA_NOTA,
                    opcoes=(_OPCAO_SIM, _OPCAO_NAO),
                    contexto=contexto,
                    validade=_VALIDADE_PERGUNTA,
                ),
                self.salvar("escolha", {}),
            ]
        )

    async def _passo_escolha(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        escolha = _escolha_numerada(entrada)
        if escolha == "1":
            return Ok(
                [
                    EnviarTexto(_PEDIR_NOTA),
                    self.salvar("nota", {}),
                ]
            )
        if escolha == "2":
            return Ok([EnviarTexto(_CANCELADO), LimparEstado()])
        return await self.iniciar(entrada, contexto)

    async def _passo_nota(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, MensagemRecebida):
            return _pedir_nota(self)
        texto = entrada.texto.strip()
        if not texto:
            return _pedir_nota(self)
        resultado = await self._criar_nota(contexto.usuario.id, texto)
        if isinstance(resultado, Err):
            return resultado
        return Ok([EnviarTexto(_NOTA_CRIADA), LimparEstado()])


def _escolha_numerada(entrada: Entrada) -> str | None:
    if isinstance(entrada, RespostaOpcao):
        if entrada.opcao_id.strip() in {"1", "2"}:
            return entrada.opcao_id.strip()
        texto = entrada.texto.strip()
        if texto in {"1", "2"}:
            return texto
        return None
    if isinstance(entrada, MensagemRecebida):
        texto = entrada.texto.strip()
        if texto in {"1", "2"}:
            return texto
    return None


def _pedir_nota(fluxo: FluxoPorPassos) -> Resultado[list[Acao], list[Erro]]:
    return Ok([EnviarTexto(_PEDIR_NOTA), fluxo.salvar("nota", {})])
