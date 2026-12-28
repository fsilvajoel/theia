"""Erros do domínio de turmas."""

from typing import Final

from tehia.shared.erros import Erro

TURMA_INEXISTENTE: Final = Erro(codigo="TURMA_INEXISTENTE", mensagem="Essa turma não existe.")
