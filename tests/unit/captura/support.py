"""Dados e leitura das ações usados pelos testes do fluxo de captura."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.shared.conversa.acoes import Acao, EnviarTexto, SalvarEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)  # 09:00 em São Paulo
USUARIO_ID = UsuarioId(uuid4())
AMANHA = datetime.fromisoformat("2026-12-13T09:00:00-03:00")


def two_tasks() -> list[TarefaExtraida]:
    return [
        TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3),
        TarefaExtraida(descricao="Comprar pão", quando=None, peso=1),
    ]


def build_context(agora: datetime = AGORA) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
        ),
        agora=agora,
        id_entrada="m1",
        flags={},
    )


def build_state(passo: str, dados: DadosEstado) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="captura",
        passo=passo,
        dados=dados,
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def actions_of(resultado: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return list(resultado.valor)


def sent_keys(lista: list[Acao]) -> list[str]:
    return [a.chave for a in lista if isinstance(a, EnviarTexto)]


def saved_state(lista: list[Acao]) -> SalvarEstado:
    encontrados = [a for a in lista if isinstance(a, SalvarEstado)]
    assert len(encontrados) == 1
    return encontrados[0]
