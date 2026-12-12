"""Registro dos fluxos conhecidos pelo roteador de conversa."""

from collections.abc import Mapping, Sequence
from re import Pattern
from types import MappingProxyType

from tehia.shared.conversa.fluxo import Fluxo


class RegistroFluxos:
    """Mantém os fluxos por nome e guarda comandos e regras para etapas futuras.

    O roteador mínimo ainda não interpreta comandos nem regras; eles ficam
    expostos em propriedades somente leitura para as próximas etapas.
    """

    def __init__(
        self,
        fluxos: Sequence[Fluxo] = (),
        comandos: Mapping[str, str] | None = None,
        regras: Sequence[tuple[Pattern[str], str]] | None = None,
    ) -> None:
        por_nome: dict[str, Fluxo] = {}
        for fluxo in fluxos:
            nome = fluxo.nome
            if nome in por_nome:
                raise ValueError("registro.fluxo_duplicado")
            por_nome[nome] = fluxo
        self._fluxos = por_nome
        self._comandos: Mapping[str, str] = (
            MappingProxyType(dict(comandos)) if comandos is not None else MappingProxyType({})
        )
        self._regras: tuple[tuple[Pattern[str], str], ...] = (
            tuple(regras) if regras is not None else ()
        )

    @property
    def comandos(self) -> Mapping[str, str]:
        return self._comandos

    @property
    def regras(self) -> Sequence[tuple[Pattern[str], str]]:
        return self._regras

    @property
    def nomes(self) -> tuple[str, ...]:
        return tuple(self._fluxos)

    def obter(self, nome: str) -> Fluxo | None:
        return self._fluxos.get(nome)
