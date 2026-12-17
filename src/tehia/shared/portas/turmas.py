"""Porta da vaga na turma do desafio, usada pelo cadastro."""

from collections.abc import Awaitable, Callable
from enum import StrEnum

from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Resultado


class SituacaoVaga(StrEnum):
    GARANTIDA = "garantida"
    FILA_DE_ESPERA = "fila_de_espera"
    AMANHA = "amanha"


# Não faz commit: a reserva entra na transação da mensagem.
ReservarVaga = Callable[[UsuarioId], Awaitable[Resultado[SituacaoVaga, list[Erro]]]]
