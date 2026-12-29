"""Fiação real: ``EtapaOpcao`` entrega a resposta (número ou voto) ao ``FluxoLembrete``."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.porta_lembrete import PortaFake
from tests.unit.lembretes.support import (
    AGORA,
    TAREFA_ID,
    USUARIO_ID,
    build_context,
    build_message,
    build_option,
    has_state_change,
)

from tehia.modulos.conversa.app.etapa_opcao import EtapaOpcao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.shared.conversa.acoes import (
    Agendar,
    RegistrarEvento,
)
from tehia.shared.ids import PerguntaId
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    LembreteAtivo,
)
from tehia.shared.portas.perguntas import PerguntaAberta


class _ConfigFake(LeituraConfiguracaoPort):
    """Fake de configuração para testes."""

    def __init__(self, intervalo_reduzido: int | None = None) -> None:
        self._intervalo_reduzido = intervalo_reduzido

    def get(self, chave: str) -> str | None:
        if chave == "lembrete.intervalo_reduzido_minutos" and self._intervalo_reduzido is not None:
            return str(self._intervalo_reduzido)
        return None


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

    entrada = build_option(str(pergunta_id), rotulo) if por_voto else build_message(numero)
    decisao = await etapa.aplicar(entrada, None, build_context())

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
    assert not has_state_change(decisao.acoes)
