"""Sequência que perdoa: coringa semanal e resgate por tarefa (funções puras, sem I/O).

A "semana" é a semana ISO (segunda a domingo) do dia local. Dias sem fechamento
(serviço fora do ar, lembretes pausados) são neutros: não contam nem quebram.
"""

from dataclasses import dataclass, replace
from datetime import date, timedelta
from enum import StrEnum
from typing import Final

PESO_MINIMO_RESGATE: Final = 3
INTERVALO_RESGATE: Final = timedelta(days=7)


class Situacao(StrEnum):
    """Como o dia fechou."""

    NA_META = "na_meta"
    CORINGA = "coringa"
    QUEBROU_COM_RESGATE = "quebrou_com_resgate"
    QUEBROU_SEM_RESGATE = "quebrou_sem_resgate"
    RESGATADA = "resgatada"
    SEM_SEQUENCIA = "sem_sequencia"


@dataclass(frozen=True, slots=True)
class EstadoSequencia:
    atual: int = 0
    maior: int = 0
    coringa_usado_semana: str | None = None
    resgate_usado_em: date | None = None
    quebrada_em: date | None = None
    """Dia que quebrou a sequência, se ainda cabe resgate no dia seguinte."""
    antes_da_quebra: int = 0
    ultimo_dia: date | None = None


@dataclass(frozen=True, slots=True)
class Fechamento:
    estado: EstadoSequencia
    situacao: Situacao


def semana_de(dia: date) -> str:
    ano, semana, _ = dia.isocalendar()
    return f"{ano}-W{semana:02d}"


def _resgate_disponivel(estado: EstadoSequencia, em: date) -> bool:
    """No máximo um resgate em qualquer janela móvel de 7 dias."""
    return estado.resgate_usado_em is None or em - estado.resgate_usado_em >= INTERVALO_RESGATE


def resgatar(estado: EstadoSequencia, hoje: date) -> EstadoSequencia | None:
    """Restaura a sequência quebrada ontem; ``None`` se não há o que resgatar.

    Quem chama já conferiu que hoje houve tarefa de peso 3 ou mais.
    """
    if estado.quebrada_em != hoje - timedelta(days=1) or not _resgate_disponivel(estado, hoje):
        return None
    atual = estado.antes_da_quebra + estado.atual
    return replace(
        estado,
        atual=atual,
        maior=max(estado.maior, atual),
        resgate_usado_em=hoje,
        quebrada_em=None,
        antes_da_quebra=0,
    )


def fechar_dia(estado: EstadoSequencia, dia: date, na_meta: bool) -> Fechamento:
    """Fecha um dia. Dias já fechados (ou anteriores) não mudam o estado.

    O dia do resgate nunca quebra de novo a sequência que acabou de voltar.
    """
    if estado.ultimo_dia is not None and dia <= estado.ultimo_dia:
        return Fechamento(estado, Situacao.NA_META if na_meta else Situacao.SEM_SEQUENCIA)
    novo = replace(estado, ultimo_dia=dia)
    resgatada_hoje = estado.resgate_usado_em == dia
    if na_meta:
        atual = estado.atual + 1
        novo = replace(novo, atual=atual, maior=max(estado.maior, atual))
        return Fechamento(novo, Situacao.RESGATADA if resgatada_hoje else Situacao.NA_META)
    if resgatada_hoje:
        return Fechamento(novo, Situacao.RESGATADA)
    if estado.atual == 0:
        return Fechamento(novo, Situacao.SEM_SEQUENCIA)
    semana = semana_de(dia)
    if estado.coringa_usado_semana != semana:
        return Fechamento(replace(novo, coringa_usado_semana=semana), Situacao.CORINGA)
    com_resgate = _resgate_disponivel(estado, dia + timedelta(days=1))
    novo = replace(
        novo,
        atual=0,
        quebrada_em=dia if com_resgate else None,
        antes_da_quebra=estado.atual if com_resgate else 0,
    )
    situacao = Situacao.QUEBROU_COM_RESGATE if com_resgate else Situacao.QUEBROU_SEM_RESGATE
    return Fechamento(novo, situacao)
