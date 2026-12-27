"""Fiação real: ``EtapaOpcao`` entrega a resposta (número ou voto) ao ``FluxoLembrete``."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.porta_lembrete import PortaFake

from tehia.modulos.conversa.app.etapa_opcao import EtapaOpcao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    LimparEstado,
    RegistrarEvento,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    LembreteAtivo,
)
from tehia.shared.portas.perguntas import PerguntaAberta
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
TAREFA_ID = UUID("11111111-1111-1111-1111-111111111111")


class _ConfigFake(LeituraConfiguracaoPort):
    """Fake de configuração para testes."""

    def __init__(self, intervalo_reduzido: int | None = None) -> None:
        self._intervalo_reduzido = intervalo_reduzido

    def get(self, chave: str) -> str | None:
        if chave == "lembrete.intervalo_reduzido_minutos" and self._intervalo_reduzido is not None:
            return str(self._intervalo_reduzido)
        return None


def _contexto(agora: datetime = AGORA) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino="destino-de-teste",
        ),
        agora=agora,
        id_entrada="e1",
        flags={},
    )


def _evento(
    tipo: str = "lembrete.toque",
    dados: DadosEstado | None = None,
) -> EventoProativo:
    return EventoProativo(
        id_evento="ev1",
        usuario_id=USUARIO_ID,
        fluxo="lembrete",
        tipo=tipo,
        dados=dados if dados is not None else {},
        disparado_em=AGORA,
    )


def _dados_toque(toque: int = 1, devido_em: str | None = None) -> DadosEstado:
    dados: dict[str, str | int | bool | None] = {"tarefa_id": str(TAREFA_ID), "toque": toque}
    if devido_em is not None:
        dados["devido_em"] = devido_em
    return dados


def _msg(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente="destino-de-teste",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )


def _opcao(opcao_id: str, texto: str = "qualquer") -> RespostaOpcao:
    return RespostaOpcao(opcao_id=opcao_id, texto=texto)


def _acoes(resultado: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return list(resultado.valor)


def _tem_salvar_ou_limpar(acoes: list[Acao]) -> bool:
    return any(isinstance(a, SalvarEstado | LimparEstado) for a in acoes)


def _registro_com_fluxo(fluxo: FluxoLembrete) -> RegistroFluxos:
    return RegistroFluxos(fluxos=[fluxo])


def _criar_pergunta(
    perguntas: FakePerguntas,
    pergunta_id: PerguntaId,
    criado_em: datetime,
    expira_em: datetime,
    respondida_em: datetime | None = None,
) -> None:
    """Cria uma pergunta aberta no FakePerguntas."""
    perguntas._perguntas[pergunta_id] = PerguntaAberta(
        pergunta_id=pergunta_id,
        usuario_id=USUARIO_ID,
        fluxo="lembrete",
        opcoes=("Fiz", "Adiar 15 min", "Hoje não"),
        criada_em=criado_em,
        expira_em=expira_em,
        respondida_em=respondida_em,
    )


@pytest.mark.parametrize("por_voto", [False, True], ids=["texto-numerado", "voto"])
@pytest.mark.parametrize(
    ("numero", "rotulo", "escolha_esperada", "deve_agendar_proximo"),
    [
        ("1", "Fiz", "fiz", False),
        ("2", "Adiar 15 min", "adiar", True),
        ("3", "Hoje não", "hoje_nao", False),
    ],
)
async def test_etapa_opcao_entrega_a_resposta_ao_fluxo_de_lembrete(
    por_voto: bool,
    numero: str,
    rotulo: str,
    escolha_esperada: str,
    deve_agendar_proximo: bool,
) -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    perguntas = FakePerguntas()
    pergunta_id = PerguntaId(uuid4())
    _criar_pergunta(perguntas, pergunta_id, AGORA, AGORA + timedelta(hours=12))
    etapa = EtapaOpcao(registro=_registro_com_fluxo(fluxo), perguntas=perguntas)

    entrada = _opcao(str(pergunta_id), rotulo) if por_voto else _msg(numero)
    decisao = await etapa.aplicar(entrada, None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "opcao"
    eventos = [a for a in decisao.acoes if isinstance(a, RegistrarEvento)]
    respondido = next(e for e in eventos if e.tipo == "lembrete.respondido")
    assert respondido.dados.get("resposta") == escolha_esperada
    assert respondido.dados.get("toque") == 1
    agendados = [a for a in decisao.acoes if isinstance(a, Agendar)]
    if deve_agendar_proximo:
        assert len(agendados) == 1
        assert agendados[0].dados["toque"] == 2
    else:
        assert agendados == []
    assert not _tem_salvar_ou_limpar(decisao.acoes)
