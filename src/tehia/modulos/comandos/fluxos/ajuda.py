from typing import ClassVar, Protocol

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.resultado import Ok, Resultado


class Config(Protocol):
    def get(self, chave: str) -> str | None: ...


def help_messages(config: Config | None) -> list[Acao]:
    """Texto de ajuda conforme as flags ligadas."""
    challenges = config is not None and config.get("desafios_ativos") == "true"
    key = "lista_com_desafio" if challenges else "lista"
    if config is not None and config.get("jogo_unico_ativo") == "true":
        key += "_jogo_unico"
    messages: list[Acao] = [EnviarTexto(ChaveTexto(f"comandos.ajuda.{key}"))]
    if config is not None and config.get("meta_diaria_ativa") == "true":
        messages.append(EnviarTexto(ChaveTexto("comandos.ajuda.meta_diaria")))
    return messages


class FluxoAjuda(FluxoPorPassos):
    """AJUDA: lista os comandos disponíveis em frases curtas."""

    nome: ClassVar[str] = "ajuda"
    passos: ClassVar[dict[str, str]] = {}

    def __init__(self, config: Config | None = None) -> None:
        self._config = config

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok(help_messages(self._config))
