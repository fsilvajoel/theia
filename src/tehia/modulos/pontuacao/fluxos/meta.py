"""Fluxo META: pessoa escolhe a meta diária (a partir de 3 pontos).

Se há histórico de pontos fechados, oferece a sugestão e espera sim/não.
Sem histórico, pergunta direto o número.
Número >= 3 grava via DefinirMetaCasoDeUso e responde confirmacao.
Número < 3 responde minimo e espera sim (grava 3) ou não (encerra sem alterar, responde pulou).
Na sugestão, sim grava a meta sugerida, dígitos são sempre pontos e o resto pergunta o número.
Texto com um único número (ex.: "quero 10 pontos") usa esse número.
Texto sem número, ou com números distintos, responde invalida e mantém o estado.
Palavra "pular" responde pulou sem gravar.
Se o dia já fechou (caso de uso devolve None), responde pulou.
"""

import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from typing import ClassVar, Final

from tehia.modulos.pontuacao.casos_de_uso.meta import (
    DefinirMetaCasoDeUso,
    DefinirMetaIn,
    SugerirMetaCasoDeUso,
    SugerirMetaIn,
)
from tehia.modulos.pontuacao.dominio.meta import DIAS_DE_HISTORICO, META_MINIMA
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import (
    AWAITS_CONFIRMATION,
    ESPERA_NUMERO,
    DadosEstado,
    EstadoConversa,
)
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok, Resultado
from tehia.shared.tempo import dia_local

_FLUXO: Final = "meta"
_PASSO_PERGUNTA: Final = "pergunta"
_PASSO_MINIMO: Final = "minimo"
_CANCELAR: Final = "pular"
_YES_WORDS: Final = frozenset({"sim", "s", "yes", "y"})
_VALIDADE: Final = timedelta(hours=2)


def _hoje(contexto: Contexto) -> date:
    return date.fromisoformat(dia_local(contexto.agora, contexto.usuario.fuso))


def _texto(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida):
        return entrada.texto.strip().lower()
    return ""


_PADRAO_INTEIRO: Final = re.compile(r"-?\d+")


def suggestion_data(goal: int, expires_at: datetime) -> DadosEstado:
    """Estado do passo que oferece uma meta: aceita "sim" ou um número."""
    return {
        ESPERA_NUMERO: True,
        AWAITS_CONFIRMATION: True,
        "expira_em": expires_at.isoformat(),
        "sugestao": goal,
    }


def _eh_numero(texto: str) -> int | None:
    """Extrai o inteiro do texto ("10", "quero 10 pontos", "10pts").

    Sem número, ou com números distintos (ambíguo), devolve None.
    """
    valores = {int(achado) for achado in _PADRAO_INTEIRO.findall(texto)}
    if len(valores) != 1:
        return None
    return next(iter(valores))


def _saida(texto: str, estado: EstadoConversa, contexto: Contexto) -> list[Acao] | None:
    """Encerramento por pular ou por prazo vencido; None se o passo segue."""
    expira_em = estado.dados.get("expira_em")
    vencido = not isinstance(expira_em, str) or contexto.agora >= datetime.fromisoformat(expira_em)
    if texto == _CANCELAR or vencido:
        return [EnviarTexto(ChaveTexto("checkin.meta.pulou")), LimparEstado()]
    return None


def _resposta(chave: str, **variaveis: str) -> list[Acao]:
    return [EnviarTexto(ChaveTexto(f"checkin.meta.{chave}"), variaveis)]


class FluxoMeta(FluxoPorPassos):
    """META: escolhe a meta do dia local da pessoa."""

    nome: ClassVar[str] = _FLUXO
    passos: ClassVar[Mapping[str, str]] = {
        _PASSO_PERGUNTA: "_passo_pergunta",
        _PASSO_MINIMO: "_passo_minimo",
    }

    def __init__(
        self,
        sugerir: SugerirMetaCasoDeUso,
        definir: DefinirMetaCasoDeUso,
        dias: RepositorioDias,
    ) -> None:
        self._sugerir = sugerir
        self._definir = definir
        self._dias = dias

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        hoje = _hoje(contexto)
        desde = hoje - timedelta(days=DIAS_DE_HISTORICO)
        ate = hoje - timedelta(days=1)
        historico = await self._dias.pontos_fechados(contexto.usuario.id, desde, ate)
        tem_historico = len(historico) > 0
        sugestao = await self._sugerir.executar(SugerirMetaIn(contexto.usuario.id, hoje))
        if tem_historico:
            # Há pelo menos um dia fechado: oferece a sugestão, mesmo se igual a META_PADRAO.
            dados = suggestion_data(sugestao, contexto.agora + _VALIDADE)
            return Ok(
                [
                    EnviarTexto(
                        ChaveTexto("checkin.meta.sugestao_historico"), {"meta": str(sugestao)}
                    ),
                    self.salvar(_PASSO_MINIMO, dados),
                ]
            )
        # Sem histórico: pergunta direto
        dados = {
            ESPERA_NUMERO: True,
            "expira_em": (contexto.agora + _VALIDADE).isoformat(),
        }
        return Ok(
            [EnviarTexto(ChaveTexto("checkin.meta.pergunta")), self.salvar(_PASSO_PERGUNTA, dados)]
        )

    async def _passo_pergunta(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = _texto(entrada)
        saida = _saida(texto, estado, contexto)
        if saida is not None:
            return Ok(saida)

        numero = _eh_numero(texto)
        if numero is None:
            return Ok(_resposta("invalida"))

        if numero < META_MINIMA:
            # Menor que 3: pergunta se aceita o mínimo (sem a sugestão, o "sim" grava 3)
            dados: DadosEstado = {
                **{chave: valor for chave, valor in estado.dados.items() if chave != "sugestao"},
                "tentativa": numero,
                ESPERA_NUMERO: True,
                AWAITS_CONFIRMATION: True,
            }
            return Ok(
                [EnviarTexto(ChaveTexto("checkin.meta.minimo")), self.salvar(_PASSO_MINIMO, dados)]
            )

        # Grava a meta
        hoje = _hoje(contexto)
        gravou = await self._definir.executar(DefinirMetaIn(contexto.usuario.id, hoje, numero))
        if gravou is None:
            return Ok([EnviarTexto(ChaveTexto("checkin.meta.pulou")), LimparEstado()])
        return Ok(
            [
                EnviarTexto(ChaveTexto("checkin.meta.confirmacao"), {"meta": str(gravou)}),
                LimparEstado(),
            ]
        )

    async def _passo_minimo(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = _texto(entrada)
        saida = _saida(texto, estado, contexto)
        if saida is not None:
            return Ok(saida)

        # Se veio de sugestao_historico, estado tem "sugestao"
        sugestao = estado.dados.get("sugestao")
        if isinstance(sugestao, int):
            # Resposta à sugestão do histórico: sim grava, não cai na pergunta
            if texto.rstrip(".! ") in _YES_WORDS:
                hoje = _hoje(contexto)
                gravou = await self._definir.executar(
                    DefinirMetaIn(contexto.usuario.id, hoje, sugestao)
                )
                if gravou is None:
                    return Ok([*_resposta("pulou"), LimparEstado()])
                return Ok(
                    [
                        EnviarTexto(ChaveTexto("checkin.meta.confirmacao"), {"meta": str(gravou)}),
                        LimparEstado(),
                    ]
                )
            if _eh_numero(texto) is not None:
                return await self._passo_pergunta(entrada, estado, contexto)
            # Não aceitou a sugestão: cai na pergunta normal
            dados: DadosEstado = {
                ESPERA_NUMERO: True,
                "expira_em": estado.dados.get(
                    "expira_em", (contexto.agora + _VALIDADE).isoformat()
                ),
            }
            return Ok(
                [
                    EnviarTexto(ChaveTexto("checkin.meta.pergunta")),
                    self.salvar(_PASSO_PERGUNTA, dados),
                ]
            )

        # Veio de minimo (número < 3): sim grava 3, não encerra
        if texto in ("sim", "s", "yes", "y", "1"):
            hoje = _hoje(contexto)
            gravou = await self._definir.executar(
                DefinirMetaIn(contexto.usuario.id, hoje, META_MINIMA)
            )
            if gravou is None:
                return Ok([*_resposta("pulou"), LimparEstado()])
            return Ok(
                [
                    EnviarTexto(ChaveTexto("checkin.meta.confirmacao"), {"meta": str(gravou)}),
                    LimparEstado(),
                ]
            )

        if texto in ("nao", "não", "no", "n", "2"):
            return Ok([*_resposta("pulou"), LimparEstado()])

        return Ok(_resposta("invalida"))
