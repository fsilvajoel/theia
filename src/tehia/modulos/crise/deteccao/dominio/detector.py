import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .normalizar import normalizar

_CAMINHO_PADRAO = Path(__file__).with_name("termos_v1.toml")
# Forma agressiva interna: toda sequência de letras iguais vira uma só.
# Cobre exageros cuja forma canônica tem letra dobrada ("morrrer",
# "queroo morrer"), que a normalização pública (3+ -> 1) não alcança.
_LETRAS_REPETIDAS = re.compile(r"([a-z])\1+")


def _forma_agressiva(texto_normalizado: str) -> str:
    return _LETRAS_REPETIDAS.sub(r"\1", texto_normalizado)


@dataclass(frozen=True, slots=True)
class SinalCrise:
    """Resultado do detector: só o id do termo e a versão da lista, nunca o texto."""

    termo_id: str
    versao_lista: str


@dataclass(frozen=True, slots=True)
class _Entrada:
    termo_id: str
    # Padrões já normalizados e cercados de espaços, para casar por palavra.
    padroes: tuple[str, ...]


class DetectorCrise:
    """Detector determinístico e síncrono: sem IA, sem rede, sem I/O ao detectar.

    A lista (TOML) é carregada na construção; `detectar` só normaliza o
    texto e casa os padrões, na ordem da lista. A primeira entrada que
    casar vence, de forma determinística.
    """

    def __init__(
        self,
        entradas: Sequence[tuple[str, Sequence[str]]] | None = None,
        versao_lista: str | None = None,
    ) -> None:
        if entradas is None:
            carregado = _carregar(_CAMINHO_PADRAO)
            entradas = carregado[1]
            versao_lista = versao_lista or carregado[0]
        self._versao_lista = versao_lista or "v1"
        normalizadas: list[_Entrada] = []
        for termo_id, padroes in entradas:
            if not termo_id.strip():
                raise ValueError("termo_id vazio na lista de crise")
            prontos: list[str] = []
            for padrao in padroes:
                normalizado = normalizar(padrao)
                if not normalizado:
                    raise ValueError(f"padrão vazio em {termo_id!r} na lista de crise")
                for forma in (normalizado, _forma_agressiva(normalizado)):
                    com_espacos = f" {forma} "
                    if com_espacos not in prontos:
                        prontos.append(com_espacos)
            if not prontos:
                raise ValueError(f"termo {termo_id!r} sem padrões na lista de crise")
            normalizadas.append(_Entrada(termo_id=termo_id, padroes=tuple(prontos)))
        self._entradas: tuple[_Entrada, ...] = tuple(normalizadas)

    @classmethod
    def padrao(cls) -> "DetectorCrise":
        """Detector com a lista versionada `termos_v1.toml` ao lado deste arquivo."""
        return cls()

    @property
    def versao_lista(self) -> str:
        return self._versao_lista

    def detectar(self, texto: str) -> SinalCrise | None:
        """Devolve `SinalCrise` se algum termo casar; caso contrário, `None`."""
        normalizado = normalizar(texto)
        if not normalizado:
            return None
        buscas = (f" {normalizado} ", f" {_forma_agressiva(normalizado)} ")
        for entrada in self._entradas:
            if any(padrao in busca for busca in buscas for padrao in entrada.padroes):
                return SinalCrise(
                    termo_id=entrada.termo_id,
                    versao_lista=self._versao_lista,
                )
        return None


def carregar_detector(caminho: Path | None = None) -> DetectorCrise:
    """Carrega um detector a partir de um TOML de termos (padrão: `termos_v1.toml`)."""
    versao_lista, entradas = _carregar(caminho or _CAMINHO_PADRAO)
    return DetectorCrise(entradas=entradas, versao_lista=versao_lista)


@lru_cache(maxsize=1)
def _detector_padrao() -> DetectorCrise:
    return DetectorCrise.padrao()


def detectar(texto: str) -> SinalCrise | None:
    """Atalho puro para o detector padrão: `detectar(texto) -> SinalCrise | None`."""
    return _detector_padrao().detectar(texto)


def _carregar(caminho: Path) -> tuple[str, tuple[tuple[str, tuple[str, ...]], ...]]:
    with caminho.open("rb") as arquivo:
        dados = tomllib.load(arquivo)
    versao = dados.get("versao_lista")
    if not isinstance(versao, str) or not versao.strip():
        raise ValueError("lista de crise sem 'versao_lista' válida")
    termos = dados.get("termos")
    if not isinstance(termos, list) or not termos:
        raise ValueError("lista de crise sem 'termos' válida")
    entradas: list[tuple[str, tuple[str, ...]]] = []
    vistos: set[str] = set()
    for item in termos:
        if not isinstance(item, dict):
            raise ValueError("entrada de 'termos' inválida na lista de crise")
        termo_id = item.get("id")
        if not isinstance(termo_id, str) or not termo_id.strip():
            raise ValueError("termo sem 'id' válido na lista de crise")
        if termo_id in vistos:
            raise ValueError(f"termo_id duplicado na lista de crise: {termo_id!r}")
        vistos.add(termo_id)
        padroes_brutos = item.get("padroes")
        if not isinstance(padroes_brutos, list) or not padroes_brutos:
            raise ValueError(f"termo {termo_id!r} sem 'padroes' válido na lista de crise")
        padroes: list[str] = []
        for padrao in padroes_brutos:
            if not isinstance(padrao, str) or not normalizar(padrao):
                raise ValueError(f"padrão inválido em {termo_id!r} na lista de crise")
            padroes.append(padrao)
        entradas.append((termo_id, tuple(padroes)))
    return versao, tuple(entradas)
