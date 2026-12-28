from typing import ClassVar, Protocol

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.resultado import Ok, Resultado


class Config(Protocol):
    def get(self, chave: str) -> str | None: ...


class FluxoAjuda(FluxoPorPassos):
    """AJUDA: lista os comandos disponíveis em frases curtas."""

    nome: ClassVar[str] = "ajuda"
    passos: ClassVar[dict[str, str]] = {}

    def __init__(self, config: Config | None = None) -> None:
        self._config = config

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        challenges = self._config is not None and self._config.get("desafios_ativos") == "true"
        key = "lista_com_desafio" if challenges else "lista"
        if self._config is not None and self._config.get("jogo_unico_ativo") == "true":
            key += "_jogo_unico"
        messages: list[Acao] = [EnviarTexto(ChaveTexto(f"comandos.ajuda.{key}"))]
        if self._config is not None and self._config.get("meta_diaria_ativa") == "true":
            messages.append(EnviarTexto(ChaveTexto("comandos.ajuda.meta_diaria")))
        return Ok(messages)
