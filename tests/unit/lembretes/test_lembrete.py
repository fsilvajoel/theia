"""Testes unitários do fluxo de lembrete: toque com Fiz / Adiar 15 min / Hoje não."""

from datetime import timedelta
from uuid import UUID

import pytest
from tests.fakes.porta_lembrete import PortaFake
from tests.unit.lembretes.support import (
    AGORA,
    TAREFA_ID,
    USUARIO_ID,
    actions_of,
    build_context,
    build_event,
    build_message,
    build_option,
    has_state_change,
    reminder_data,
)

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete, calcular_proximo_toque
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    Perguntar,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    LembreteAtivo,
)
from tehia.shared.resultado import Ok


class _ConfigFake(LeituraConfiguracaoPort):
    """Fake de configuração para testes."""

    def __init__(self, intervalo_reduzido: int | None = None) -> None:
        self._intervalo_reduzido = intervalo_reduzido

    def get(self, chave: str) -> str | None:
        if chave == "lembrete.intervalo_reduzido_minutos" and self._intervalo_reduzido is not None:
            return str(self._intervalo_reduzido)
        if chave == "lembrete.espacamento_recuperacao_minutos":
            return "10"
        return None


def _somente_registrar_evento(
    tipo: str, dados: dict[str, str | int | bool] | None = None
) -> list[Acao]:
    return [RegistrarEvento(TipoEvento(tipo), dados or {})]


@pytest.mark.asyncio
async def test_toque_1_pergunta_envia_e_agenda_toque_2_em_30_min() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(
        await fluxo.iniciar(
            build_event(dados=reminder_data(toque=1, devido_em=AGORA.isoformat())),
            build_context(),
        )
    )
    perguntas = [a for a in acoes if isinstance(a, Perguntar)]
    assert len(perguntas) == 1
    assert perguntas[0].chave == ChaveTexto("lembrete.toque_1")
    assert perguntas[0].opcoes == (
        ChaveTexto("lembrete.opcao_fiz"),
        ChaveTexto("lembrete.opcao_adiar"),
        ChaveTexto("lembrete.opcao_hoje_nao"),
    )
    assert perguntas[0].variaveis == {"tarefa": "Tarefa de teste"}
    assert perguntas[0].expira_em == AGORA + timedelta(hours=12)
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.enviado"), {"toque": 1, "recuperado": False})
    ]
    agendados = [a for a in acoes if isinstance(a, Agendar)]
    assert len(agendados) == 1
    assert agendados[0].chave == f"lembrete.{TAREFA_ID}.2"
    assert agendados[0].quando == AGORA + timedelta(minutes=30)
    assert agendados[0].fluxo == "lembrete"
    assert agendados[0].tipo == "lembrete.toque"
    assert agendados[0].dados == {
        "tarefa_id": str(TAREFA_ID),
        "toque": 2,
        "devido_em": (AGORA + timedelta(minutes=30)).isoformat(),
    }
    assert porta.registros == [(USUARIO_ID, TAREFA_ID, 1, AGORA)]
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_toque_3_nao_agenda_proximo_toque() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(
        await fluxo.iniciar(
            build_event(dados=reminder_data(toque=3, devido_em=AGORA.isoformat())), build_context()
        )
    )
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_toque_recusado_registra_descartado() -> None:
    porta = PortaFake()
    porta.descartados.add(TAREFA_ID)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_event(dados=reminder_data()), build_context()))
    assert acoes == _somente_registrar_evento("lembrete.descartado", {"toque": 1})
    assert porta.registros == [(USUARIO_ID, TAREFA_ID, 1, AGORA)]
    assert not has_state_change(acoes)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tipo", "dados"),
    [
        ("outro.tipo", reminder_data()),
        ("lembrete.toque", {**reminder_data(), "tarefa_id": "não-é-uuid"}),
        ("lembrete.toque", {**reminder_data(), "toque": 0}),
        ("lembrete.toque", {**reminder_data(), "toque": 4}),
        ("lembrete.toque", {**reminder_data(), "toque": "1"}),
        ("lembrete.toque", {**reminder_data(), "devido_em": 123}),
        ("lembrete.toque", {"toque": 1}),
    ],
)
async def test_dados_invalidos_registra_invalido(tipo: str, dados: DadosEstado) -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_event(tipo=tipo, dados=dados), build_context()))
    assert acoes == _somente_registrar_evento("lembrete.invalido")
    assert porta.registros == []
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_mensagem_recebida_sem_estado_retorna_vazio() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    resultado = await fluxo.iniciar(build_message("oi"), build_context())
    assert isinstance(resultado, Ok)
    assert resultado.valor == []
    assert not has_state_change(resultado.valor)


@pytest.mark.asyncio
async def test_opcao_fora_de_um_dois_tres_retorna_vazio() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_option("9"), build_context()))
    assert acoes == []
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_resposta_sem_lembrete_recente_avisa_nada_pendente() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_option("1"), build_context()))
    assert acoes == [EnviarTexto(ChaveTexto("lembrete.nada_pendente"))]
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_fiz_toque_1_conclui_cancela_toque_2_e_confirma() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_option("1"), build_context()))
    assert porta.concluidas == [(USUARIO_ID, TAREFA_ID, AGORA)]
    cancelados = [a for a in acoes if isinstance(a, Cancelar)]
    assert [c.chave for c in cancelados] == [
        f"lembrete.{TAREFA_ID}.2",
        f"lembrete.{TAREFA_ID}.2.adiado",
        f"lembrete.{TAREFA_ID}.2.recuperado1",
        f"lembrete.{TAREFA_ID}.2.recuperado2",
    ]
    assert EnviarTexto(ChaveTexto("lembrete.fiz")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "fiz", "toque": 1})
    ]
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_adiar_toque_1_cancela_agenda_adiado_e_confirma() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_option("2"), build_context()))
    cancelados = [a for a in acoes if isinstance(a, Cancelar)]
    assert [c.chave for c in cancelados] == [
        f"lembrete.{TAREFA_ID}.2",
        f"lembrete.{TAREFA_ID}.2.adiado",
        f"lembrete.{TAREFA_ID}.2.recuperado1",
        f"lembrete.{TAREFA_ID}.2.recuperado2",
    ]
    agendados = [a for a in acoes if isinstance(a, Agendar)]
    assert len(agendados) == 1
    assert agendados[0].chave == f"lembrete.{TAREFA_ID}.2.adiado"
    assert agendados[0].quando == AGORA + timedelta(minutes=15)
    assert agendados[0].fluxo == "lembrete"
    assert agendados[0].tipo == "lembrete.toque"
    assert agendados[0].dados == {
        "tarefa_id": str(TAREFA_ID),
        "toque": 2,
        "devido_em": (AGORA + timedelta(minutes=15)).isoformat(),
    }
    assert EnviarTexto(ChaveTexto("lembrete.adiado")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "adiar", "toque": 1})
    ]
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_adiar_toque_3_nao_agenda_nem_cancela() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=3)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_option("2"), build_context()))
    assert not any(isinstance(a, Cancelar) for a in acoes)
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert EnviarTexto(ChaveTexto("lembrete.sem_mais_toques")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "adiar", "toque": 3})
    ]
    assert not has_state_change(acoes)


@pytest.mark.asyncio
async def test_hoje_nao_encerra_cancela_e_confirma() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=2)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = actions_of(await fluxo.iniciar(build_option("3"), build_context()))
    assert porta.encerradas == [(USUARIO_ID, TAREFA_ID)]
    cancelados = [a for a in acoes if isinstance(a, Cancelar)]
    assert [c.chave for c in cancelados] == [
        f"lembrete.{TAREFA_ID}.3",
        f"lembrete.{TAREFA_ID}.3.adiado",
        f"lembrete.{TAREFA_ID}.3.recuperado1",
        f"lembrete.{TAREFA_ID}.3.recuperado2",
    ]
    assert EnviarTexto(ChaveTexto("lembrete.hoje_nao")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "hoje_nao", "toque": 2})
    ]
    assert not has_state_change(acoes)


def test_todas_as_chaves_de_texto_renderizam() -> None:
    textos = Textos.carregar()
    variaveis = {"tarefa": "Lembrar de tomar água"}
    for chave in (
        "lembrete.toque_1",
        "lembrete.toque_2",
        "lembrete.toque_3",
        "lembrete.opcao_fiz",
        "lembrete.opcao_adiar",
        "lembrete.opcao_hoje_nao",
        "lembrete.fiz",
        "lembrete.adiado",
        "lembrete.sem_mais_toques",
        "lembrete.hoje_nao",
        "lembrete.nada_pendente",
    ):
        resultado = textos.renderizar(ChaveTexto(chave), variaveis)
        assert isinstance(resultado, Ok), f"chave não renderizou: {chave}"


@pytest.mark.parametrize(
    ("toque", "ausencias", "reduzido", "esperado"),
    [
        (3, 0, 60, None),
        (3, 2, 60, None),
        (1, 1, 60, 30),
        (1, 2, 60, 60),
        (1, 2, None, 30),
        (1, 2, 30, 30),
        (1, 2, 10, 30),
    ],
)
def test_calcular_proximo_toque(
    toque: int, ausencias: int, reduzido: int | None, esperado: int | None
) -> None:
    proximo = calcular_proximo_toque(toque, ausencias, reduzido)
    if esperado is None:
        assert proximo is None
    else:
        assert proximo is not None
        assert proximo.toque == toque + 1
        assert proximo.intervalo_minutos == esperado


@pytest.mark.asyncio
async def test_dois_sem_resposta_usa_intervalo_reduzido() -> None:
    """Duas ocorrências consecutivas ENCERRADAS sem resposta ativam intervalo reduzido."""
    porta = PortaFake()
    # Simula histórico: duas tarefas com 3 toques (ocorrências encerradas) sem resposta
    tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
    tarefa_2 = UUID("33333333-3333-3333-3333-333333333333")
    porta.historico_toques = [
        (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # toque 3 = encerrada
        (USUARIO_ID, tarefa_2, 3, AGORA - timedelta(hours=2), None),  # toque 3 = encerrada
    ]
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    # Config com intervalo reduzido de 60 min
    fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=60))
    acoes = actions_of(
        await fluxo.iniciar(
            build_event(dados=reminder_data(toque=1, devido_em=AGORA.isoformat())),
            build_context(),
        )
    )
    agendados = [a for a in acoes if isinstance(a, Agendar)]
    assert len(agendados) == 1
    # Deve agendar com 60 min, não 30 min
    assert agendados[0].quando == AGORA + timedelta(minutes=60)
    # Deve registrar evento ritmo_reduzido
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    ritmo_eventos = [e for e in eventos if e.tipo == "lembrete.ritmo_reduzido"]
    assert len(ritmo_eventos) == 1
    assert ritmo_eventos[0].dados["intervalo_minutos"] == 60
    # 2 anteriores encerradas sem resposta (toque atual excluído) = 2
    assert ritmo_eventos[0].dados["sem_resposta_consecutivas"] == 2
