"""Schema de extração de tarefas vindas da IA, já tratadas como dados de domínio.

A função ``validar_extracao`` é a borda: recebe o valor bruto (por exemplo, a
saída JSON desserializada da IA) e devolve somente ``TarefaExtraida`` válidas,
acumulando em pt-BR o motivo de cada item descartado.

Nota de arquitetura: o contrato de import-linter (ADR-0018) proíbe importar
frameworks nos módulos de negócio, incluindo ``pydantic`` em ``captura``, e
manda o domínio usar ``dataclasses`` da stdlib. Por isso o modelo é uma
dataclass congelada e a coerção da borda (inclusive datas ISO 8601) é feita
aqui, sem importar framework.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal, cast

MAXIMO_ITENS = 10
MAXIMO_DESCRICAO = 120

Peso = Literal[1, 3, 5]

_AUSENTE: object = object()


def _sem_fuso(valor: datetime) -> bool:
    return valor.tzinfo is None or valor.utcoffset() is None


@dataclass(frozen=True, slots=True)
class TarefaExtraida:
    """Uma tarefa extraída com descrição curta, peso e momento opcional."""

    descricao: str
    quando: datetime | None = None
    peso: Peso = 1

    def __post_init__(self) -> None:
        if not isinstance(self.descricao, str) or not self.descricao.strip():
            raise ValueError("descricao vazia ou inválida: use de 1 a 120 caracteres")
        # Apara as pontas e põe só a primeira letra em maiúscula (sem
        # str.capitalize, que baixaria o restante, como [TELEFONE]).
        texto = self.descricao.strip()
        object.__setattr__(self, "descricao", texto[0].upper() + texto[1:])
        if len(self.descricao) > MAXIMO_DESCRICAO:
            raise ValueError("descricao acima de 120 caracteres não é aceita")
        if self.quando is not None:
            if not isinstance(self.quando, datetime) or _sem_fuso(self.quando):
                raise ValueError("quando sem fuso horário: informe a data e a hora com fuso")
        peso = self.peso
        if isinstance(peso, bool):
            raise ValueError("peso deve ser 1, 3 ou 5")
        if isinstance(peso, float):
            if not peso.is_integer() or int(peso) not in (1, 3, 5):
                raise ValueError("peso deve ser 1, 3 ou 5")
            object.__setattr__(self, "peso", cast(Peso, int(peso)))
        elif not isinstance(peso, int) or peso not in (1, 3, 5):
            raise ValueError("peso deve ser 1, 3 ou 5")


def _extrair_campos(item: object) -> tuple[object, object, object] | None:
    """Lê descricao, quando e peso de um item bruto, sem presumir o formato."""
    if isinstance(item, Mapping):
        descricao: object = item.get("descricao", _AUSENTE)
        quando: object = item.get("quando", _AUSENTE)
        peso: object = item.get("peso", _AUSENTE)
        return descricao, quando, peso
    if isinstance(item, TarefaExtraida):
        return item.descricao, item.quando, item.peso
    if hasattr(item, "descricao") and hasattr(item, "peso"):
        descricao_atributo: object = getattr(item, "descricao", _AUSENTE)
        quando_atributo: object = getattr(item, "quando", _AUSENTE)
        peso_atributo: object = getattr(item, "peso", _AUSENTE)
        return descricao_atributo, quando_atributo, peso_atributo
    return None


def _validar_descricao(bruto: object, erros: list[str]) -> str | None:
    if bruto is _AUSENTE:
        erros.append("descricao ausente")
        return None
    if not isinstance(bruto, str):
        erros.append("descricao deve ser texto de 1 a 120 caracteres")
        return None
    if not bruto.strip():
        erros.append("descricao vazia não é aceita")
        return None
    if len(bruto) > MAXIMO_DESCRICAO:
        erros.append("descricao acima de 120 caracteres não é aceita")
        return None
    return bruto


def _validar_quando(bruto: object, erros: list[str]) -> datetime | None:
    if bruto is _AUSENTE or bruto is None:
        return None
    if isinstance(bruto, datetime):
        if _sem_fuso(bruto):
            erros.append("quando sem fuso horário não é aceito")
            return None
        return bruto
    if isinstance(bruto, str):
        texto = bruto.strip()
        if not texto:
            erros.append("quando vazio não é aceito: use ISO 8601 com fuso horário")
            return None
        try:
            convertido = datetime.fromisoformat(texto)
        except ValueError:
            erros.append("quando inválido: use ISO 8601 com fuso horário")
            return None
        if _sem_fuso(convertido):
            erros.append("quando sem fuso horário não é aceito")
            return None
        return convertido
    if isinstance(bruto, date):
        erros.append("quando sem fuso horário não é aceito")
        return None
    erros.append("quando deve ser data e hora com fuso horário ou nulo")
    return None


def _validar_peso(bruto: object, erros: list[str]) -> Peso | None:
    if bruto is _AUSENTE:
        erros.append("peso ausente: deve ser 1, 3 ou 5")
        return None
    if isinstance(bruto, bool):
        erros.append("peso deve ser 1, 3 ou 5")
        return None
    if isinstance(bruto, float) and bruto.is_integer():
        bruto = int(bruto)
    if isinstance(bruto, int) and bruto in (1, 3, 5):
        return cast(Peso, bruto)
    erros.append("peso deve ser 1, 3 ou 5")
    return None


def _validar_item(item: object, indice: int) -> tuple[TarefaExtraida | None, str | None]:
    campos = _extrair_campos(item)
    if campos is None:
        return None, (f"item {indice} descartado: não é uma tarefa com descricao, quando e peso")
    bruto_descricao, bruto_quando, bruto_peso = campos
    erros: list[str] = []
    descricao = _validar_descricao(bruto_descricao, erros)
    quando = _validar_quando(bruto_quando, erros)
    peso = _validar_peso(bruto_peso, erros)
    if erros or descricao is None or peso is None:
        if not erros:
            erros.append("tarefa inválida")
        return None, f"item {indice} descartado: " + "; ".join(erros)
    return TarefaExtraida(descricao=descricao, quando=quando, peso=peso), None


def validar_extracao(bruto: object) -> tuple[list[TarefaExtraida], list[str]]:
    """Valida a saída bruta da IA como lista de até 10 tarefas.

    Aceita uma lista de itens (no formato devolvido pela IA, com
    ``descricao``, ``quando`` e ``peso``). Cada item inválido é descartado e
    o seu motivo, em pt-BR, entra na segunda lista. Itens além do décimo são
    ignorados, com um único motivo para o excedente. Entrada que não é lista
    devolve lista vazia e um motivo.
    """
    if not isinstance(bruto, list):
        return [], ["a extração deve ser uma lista de tarefas"]
    tarefas: list[TarefaExtraida] = []
    motivos: list[str] = []
    for indice, item in enumerate(bruto[:MAXIMO_ITENS], start=1):
        tarefa, motivo = _validar_item(item, indice)
        if tarefa is not None:
            tarefas.append(tarefa)
        elif motivo is not None:
            motivos.append(motivo)
    if len(bruto) > MAXIMO_ITENS:
        motivos.append("itens excedentes além do décimo foram ignorados (máximo de 10 tarefas)")
    return tarefas, motivos
