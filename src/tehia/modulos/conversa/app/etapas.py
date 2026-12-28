"""Etapas do roteador mínimo da conversa."""

from dataclasses import dataclass
from typing import ClassVar, Protocol

from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import PASSIVE, EstadoConversa
from tehia.shared.conversa.fluxo import Fluxo
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Err


@dataclass(frozen=True, slots=True)
class Decisao:
    etapa: str
    acoes: list[Acao]


class ConfiguracaoPort(Protocol):
    """Somente a leitura de configuração de que as etapas precisam.

    Uma implementação da porta compartilhada de configuração satisfaz esta
    porta só por oferecer ``get``; importar aquela porta aqui arrastaria
    ``pydantic`` para o domínio, o que o contrato de imports proíbe.
    """

    def get(self, chave: str) -> str | None: ...


class Etapa(Protocol):
    @property
    def nome(self) -> str: ...

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None: ...


def _decisao_erro(etapa: str, nome: str) -> Decisao:
    return Decisao(
        etapa=etapa,
        acoes=[
            EnviarTexto(ChaveTexto("geral.erro_generico")),
            LimparEstado(),
            RegistrarEvento(TipoEvento("fluxo.erro"), {"fluxo": nome}),
        ],
    )


async def _iniciar(
    fluxo: Fluxo, entrada: Entrada, contexto: Contexto, etapa: str, nome: str
) -> Decisao:
    try:
        resultado = await fluxo.iniciar(entrada, contexto)
    except Exception:
        return _decisao_erro(etapa, nome)
    if isinstance(resultado, Err):
        return _decisao_erro(etapa, nome)
    return Decisao(etapa=etapa, acoes=list(resultado.valor))


async def _tratar(
    fluxo: Fluxo,
    entrada: Entrada,
    estado: EstadoConversa,
    contexto: Contexto,
    etapa: str,
    nome: str,
) -> Decisao:
    try:
        resultado = await fluxo.tratar(entrada, estado, contexto)
    except Exception:
        return _decisao_erro(etapa, nome)
    if isinstance(resultado, Err):
        return _decisao_erro(etapa, nome)
    return Decisao(etapa=etapa, acoes=list(resultado.valor))


@dataclass(frozen=True, slots=True)
class EtapaFluxoAtivo:
    """Continua o fluxo do estado ativo, se ele ainda estiver registrado."""

    nome: ClassVar[str] = "fluxo_ativo"

    registro: RegistroFluxos

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if estado is None or estado.dados.get(PASSIVE) is True:
            return None
        nome = estado.fluxo
        fluxo = self.registro.obter(nome)
        if fluxo is None:
            return Decisao(
                etapa="fluxo_ativo",
                acoes=[EnviarTexto(ChaveTexto("geral.em_breve")), LimparEstado()],
            )
        return await _tratar(fluxo, entrada, estado, contexto, "fluxo_ativo", nome)


@dataclass(frozen=True, slots=True)
class EtapaCadastro:
    """Inicia o fluxo de cadastro para quem é novo ou está em cadastro."""

    nome: ClassVar[str] = "cadastro"

    registro: RegistroFluxos
    config: ConfiguracaoPort

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if estado is not None:
            return None
        if contexto.usuario.status not in ("novo", "em_cadastro"):
            return None
        nome = self.config.get("fluxo_cadastro") or "onboarding"
        fluxo = self.registro.obter(nome)
        if fluxo is None:
            return Decisao(
                etapa="cadastro",
                acoes=[EnviarTexto(ChaveTexto("geral.em_breve"))],
            )
        return await _iniciar(fluxo, entrada, contexto, "cadastro", nome)


@dataclass(frozen=True, slots=True)
class EtapaPadrao:
    """Inicia o fluxo padrão, ou responde que não entendeu. Sempre decide."""

    nome: ClassVar[str] = "padrao"

    registro: RegistroFluxos
    config: ConfiguracaoPort

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao:
        if not isinstance(entrada, MensagemRecebida):
            return Decisao(etapa="padrao", acoes=[])
        nome = self.config.get("fluxo_padrao") or "captura"
        fluxo = self.registro.obter(nome)
        if fluxo is None:
            return Decisao(
                etapa="padrao",
                acoes=[EnviarTexto(ChaveTexto("geral.nao_entendi"))],
            )
        return await _iniciar(fluxo, entrada, contexto, "padrao", nome)
