"""Respostas da bateria do dia: consentimento de um toque e a própria bateria.

Os fluxos não guardam estado: só o voto, o número ou o rótulo de uma pergunta aberta
chegam aqui, então texto livre nunca vira bateria. Nada gera evento com o valor.
"""

from collections.abc import Mapping
from datetime import date, datetime, time, timedelta
from typing import ClassVar, Final
from uuid import uuid4
from zoneinfo import ZoneInfo

from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.dominio.bateria import Bateria
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, Perguntar
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.resultado import Ok, Resultado
from tehia.shared.tempo import dia_local

FLUXO_CONSENTIMENTO: Final = "bateria_consentimento"
FLUXO_BATERIA: Final = "bateria"

_OPCOES_CONSENTIMENTO: Final = (
    ChaveTexto("checkin.bateria.opcao_aceito"),
    ChaveTexto("checkin.bateria.opcao_nao_aceito"),
)
# A ordem das opções é a da enquete; "pular" é sempre a última e não grava nada.
_VALORES: Final[Mapping[str, Bateria]] = {
    "1": Bateria.BAIXA,
    "2": Bateria.MEDIA,
    "3": Bateria.CHEIA,
}
_OPCOES_BATERIA: Final = (
    ChaveTexto("checkin.bateria.opcao_baixa"),
    ChaveTexto("checkin.bateria.opcao_media"),
    ChaveTexto("checkin.bateria.opcao_cheia"),
    ChaveTexto("checkin.bateria.opcao_pular"),
)


def _fim_do_dia(agora: datetime, fuso: str) -> datetime:
    """A pergunta vale até a meia-noite local: a bateria é só do dia."""
    zona = ZoneInfo(fuso)
    amanha = agora.astimezone(zona).date() + timedelta(days=1)
    return datetime.combine(amanha, time(), tzinfo=zona)


def pergunta_consentimento(agora: datetime, fuso: str) -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(uuid4()),
        fluxo=FLUXO_CONSENTIMENTO,
        chave=ChaveTexto("checkin.bateria.pergunta_consentimento"),
        opcoes=_OPCOES_CONSENTIMENTO,
        expira_em=_fim_do_dia(agora, fuso),
    )


def pergunta_bateria(agora: datetime, fuso: str) -> Perguntar:
    return Perguntar(
        pergunta_id=PerguntaId(uuid4()),
        fluxo=FLUXO_BATERIA,
        chave=ChaveTexto("checkin.bateria.pergunta"),
        opcoes=_OPCOES_BATERIA,
        expira_em=_fim_do_dia(agora, fuso),
    )


def _hoje(contexto: Contexto) -> date:
    return date.fromisoformat(dia_local(contexto.agora, contexto.usuario.fuso))


def _resposta(chave: str, **variaveis: str) -> list[Acao]:
    return [EnviarTexto(ChaveTexto(f"checkin.bateria.{chave}"), variaveis)]


class FluxoConsentimentoBateria(FluxoPorPassos):
    nome: ClassVar[str] = FLUXO_CONSENTIMENTO
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, bateria: BateriaCasoDeUso) -> None:
        self._bateria = bateria

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, RespostaOpcao) or entrada.opcao_id not in ("1", "2"):
            return Ok([])
        aceito = entrada.opcao_id == "1"
        await self._bateria.consentir(contexto.usuario.id, aceito, contexto.agora)
        if not aceito:
            return Ok(_resposta("consentimento_recusado"))
        if not contexto.flags.get("bateria_ativa", False):
            return Ok([])
        return Ok([pergunta_bateria(contexto.agora, contexto.usuario.fuso)])


class FluxoBateria(FluxoPorPassos):
    nome: ClassVar[str] = FLUXO_BATERIA
    passos: ClassVar[Mapping[str, str]] = {}

    def __init__(self, bateria: BateriaCasoDeUso, config: LeituraConfiguracaoPort) -> None:
        self._bateria = bateria
        self._config = config

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, RespostaOpcao):
            return Ok([])
        valor = _VALORES.get(entrada.opcao_id)
        if valor is None:
            return Ok(_resposta("pulou"))
        meta = await self._bateria.registrar(
            contexto.usuario.id,
            _hoje(contexto),
            valor,
            contexto.flags.get("bateria_ativa", False),
            self._config.get("bateria_encerramento"),
        )
        if meta is None:
            return Ok(_resposta("pulou"))
        return Ok(_resposta("sugestao", meta=str(meta)))
