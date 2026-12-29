"""Contexto, evento e mensagem dos testes do fluxo de lembrete."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from tehia.shared.conversa.acoes import Acao, LimparEstado, SalvarEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
TAREFA_ID = UUID("11111111-1111-1111-1111-111111111111")


def build_context(agora: datetime = AGORA) -> Contexto:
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


def build_event(tipo: str = "lembrete.toque", dados: DadosEstado | None = None) -> EventoProativo:
    return EventoProativo(
        id_evento="ev1",
        usuario_id=USUARIO_ID,
        fluxo="lembrete",
        tipo=tipo,
        dados=dados if dados is not None else {},
        disparado_em=AGORA,
    )


def reminder_data(toque: int = 1, devido_em: str | None = None) -> DadosEstado:
    dados: dict[str, str | int | bool | None] = {"tarefa_id": str(TAREFA_ID), "toque": toque}
    if devido_em is not None:
        dados["devido_em"] = devido_em
    return dados


def build_message(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente="destino-de-teste",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )


def build_option(opcao_id: str, texto: str = "qualquer") -> RespostaOpcao:
    return RespostaOpcao(opcao_id=opcao_id, texto=texto)


def actions_of(resultado: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return list(resultado.valor)


def has_state_change(lista: list[Acao]) -> bool:
    return any(isinstance(a, SalvarEstado | LimparEstado) for a in lista)
