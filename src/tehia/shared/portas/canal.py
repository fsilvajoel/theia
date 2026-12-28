from dataclasses import dataclass
from typing import Protocol

from tehia.shared.erros import Erro
from tehia.shared.resultado import Resultado

TIPO_MIDIA = "midia"
"""Foto, figurinha, vídeo, documento: chega sem texto."""


@dataclass(frozen=True, slots=True)
class ReciboEnvio:
    id_externo: str
    destino: str
    enviado_em: str


@dataclass(frozen=True, slots=True)
class MensagemRecebida:
    canal: str
    id_externo: str
    remetente: str
    tipo: str  # "texto" | "audio" | "midia"
    texto: str
    encaminhada: bool
    recebida_em: str


@dataclass(frozen=True, slots=True)
class RespostaOpcao:
    opcao_id: str
    texto: str


@dataclass(frozen=True, slots=True)
class Ignorada:
    motivo: str


@dataclass(frozen=True, slots=True)
class ErroCanal(Erro):
    pass


class CanalPort(Protocol):
    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]: ...

    async def enviar_imagem(
        self, destino: str, imagem: bytes, legenda: str
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        """Envia uma imagem PNG com legenda; a imagem não é guardada."""
        ...

    async def perguntar(
        self,
        destino: str,
        pergunta_id: str,
        texto: str,
        opcoes: tuple[str, ...],
    ) -> Resultado[ReciboEnvio, ErroCanal]: ...

    def normalizar(self, payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada: ...
