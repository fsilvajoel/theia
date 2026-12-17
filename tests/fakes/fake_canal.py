from collections.abc import Callable
from dataclasses import dataclass, field

from tehia.shared.portas.canal import (
    CanalPort,
    ErroCanal,
    Ignorada,
    MensagemRecebida,
    ReciboEnvio,
    RespostaOpcao,
)
from tehia.shared.resultado import Ok, Resultado


@dataclass
class FakeCanal(CanalPort):
    mensagens_enviadas: list[tuple[str, str]] = field(default_factory=list)
    perguntas_feitas: list[tuple[str, str, str, tuple[str, ...]]] = field(default_factory=list)
    imagens_enviadas: list[tuple[str, bytes, str]] = field(default_factory=list)
    normalizar_retorno: MensagemRecebida | RespostaOpcao | Ignorada | None = None
    normalizar_side_effect: (
        Callable[[object], MensagemRecebida | RespostaOpcao | Ignorada] | None
    ) = None

    async def enviar_texto(self, destino: str, texto: str) -> Resultado[ReciboEnvio, ErroCanal]:
        self.mensagens_enviadas.append((destino, texto))
        return Ok(
            ReciboEnvio(
                id_externo="fake-id",
                destino=destino,
                enviado_em="2026-12-11T00:00:00Z",
            )
        )

    async def enviar_imagem(
        self, destino: str, imagem: bytes, legenda: str
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        self.imagens_enviadas.append((destino, imagem, legenda))
        return Ok(
            ReciboEnvio(
                id_externo="fake-imagem-id",
                destino=destino,
                enviado_em="2026-12-11T00:00:00Z",
            )
        )

    async def perguntar(
        self,
        destino: str,
        pergunta_id: str,
        texto: str,
        opcoes: tuple[str, ...],
    ) -> Resultado[ReciboEnvio, ErroCanal]:
        self.perguntas_feitas.append((destino, pergunta_id, texto, opcoes))
        return Ok(
            ReciboEnvio(
                id_externo="fake-pergunta-id",
                destino=destino,
                enviado_em="2026-12-11T00:00:00Z",
            )
        )

    def normalizar(self, payload: object) -> MensagemRecebida | RespostaOpcao | Ignorada:
        if self.normalizar_side_effect is not None:
            return self.normalizar_side_effect(payload)
        if self.normalizar_retorno is not None:
            return self.normalizar_retorno
        return Ignorada(motivo="sem retorno configurado")
