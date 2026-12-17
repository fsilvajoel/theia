"""Pergunta da bateria do dia logo depois do check-in (desligada sem a flag)."""

from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.perguntas.pergunta.infra.repositorio import PerguntasSQL
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso, PerguntaDoCheckin
from tehia.modulos.pontuacao.fluxos.bateria import pergunta_bateria, pergunta_consentimento
from tehia.modulos.pontuacao.infra.repositorio import (
    RepositorioBateriaSqlAlchemy,
    RepositorioDiasSqlAlchemy,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.resultado import Err
from tehia.shared.tempo import dia_local

from .fechamento import _texto


def montar_bateria(sessao: AsyncSession) -> BateriaCasoDeUso:
    return BateriaCasoDeUso(RepositorioBateriaSqlAlchemy(sessao), RepositorioDiasSqlAlchemy(sessao))


@dataclass(frozen=True, slots=True)
class PerguntaBateria:
    bateria: BateriaCasoDeUso
    perguntas: PerguntasPort
    canal: CanalPort
    textos: Textos
    config: LeituraConfiguracaoPort

    async def perguntar(
        self, usuario_id: UsuarioId, destino: str, fuso: str, agora: datetime
    ) -> None:
        """Envia e só então registra: pergunta que não chegou não pode capturar um "1".

        O commit é de quem chamou (o registro da pergunta já faz o dele).
        """
        tipo = await self.bateria.pergunta_do_checkin(
            usuario_id,
            date.fromisoformat(dia_local(agora, fuso)),
            self.config.get("bateria_ativa") == "true",
            self.config.get("bateria_encerramento"),
            agora,
        )
        if tipo is PerguntaDoCheckin.NENHUMA:
            return
        pergunta = (
            pergunta_consentimento(agora, fuso)
            if tipo is PerguntaDoCheckin.CONSENTIMENTO
            else pergunta_bateria(agora, fuso)
        )
        opcoes = tuple(_texto(self.textos, opcao) for opcao in pergunta.opcoes)
        envio = await self.canal.perguntar(
            destino, str(pergunta.pergunta_id), _texto(self.textos, pergunta.chave), opcoes
        )
        if isinstance(envio, Err):
            raise RuntimeError(envio.erro.codigo)
        await self.perguntas.registrar(usuario_id, pergunta, opcoes, agora)


class PerguntaBateriaSQL(PerguntaBateria):
    def __init__(
        self,
        sessao: AsyncSession,
        canal: CanalPort,
        textos: Textos,
        config: LeituraConfiguracaoPort,
    ) -> None:
        super().__init__(montar_bateria(sessao), PerguntasSQL(sessao), canal, textos, config)
