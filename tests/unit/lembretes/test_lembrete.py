"""Testes unitários do fluxo de lembrete: toque com Fiz / Adiar 15 min / Hoje não."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from tests.fakes.porta_lembrete import PortaFake

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete, calcular_proximo_toque
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    LembreteAtivo,
)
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
        if chave == "lembrete.espacamento_recuperacao_minutos":
            return "10"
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


def _somente_registrar_evento(
    tipo: str, dados: dict[str, str | int | bool] | None = None
) -> list[Acao]:
    return [RegistrarEvento(TipoEvento(tipo), dados or {})]


def _tem_salvar_ou_limpar(acoes: list[Acao]) -> bool:
    return any(isinstance(a, SalvarEstado | LimparEstado) for a in acoes)


@pytest.mark.asyncio
async def test_toque_1_pergunta_envia_e_agenda_toque_2_em_30_min() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(
        await fluxo.iniciar(
            _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
            _contexto(),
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
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_toque_3_nao_agenda_proximo_toque() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(
        await fluxo.iniciar(
            _evento(dados=_dados_toque(toque=3, devido_em=AGORA.isoformat())), _contexto()
        )
    )
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_toque_recusado_registra_descartado() -> None:
    porta = PortaFake()
    porta.descartados.add(TAREFA_ID)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_evento(dados=_dados_toque()), _contexto()))
    assert acoes == _somente_registrar_evento("lembrete.descartado", {"toque": 1})
    assert porta.registros == [(USUARIO_ID, TAREFA_ID, 1, AGORA)]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tipo", "dados"),
    [
        ("outro.tipo", _dados_toque()),
        ("lembrete.toque", {**_dados_toque(), "tarefa_id": "não-é-uuid"}),
        ("lembrete.toque", {**_dados_toque(), "toque": 0}),
        ("lembrete.toque", {**_dados_toque(), "toque": 4}),
        ("lembrete.toque", {**_dados_toque(), "toque": "1"}),
        ("lembrete.toque", {**_dados_toque(), "devido_em": 123}),
        ("lembrete.toque", {"toque": 1}),
    ],
)
async def test_dados_invalidos_registra_invalido(tipo: str, dados: DadosEstado) -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_evento(tipo=tipo, dados=dados), _contexto()))
    assert acoes == _somente_registrar_evento("lembrete.invalido")
    assert porta.registros == []
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_mensagem_recebida_sem_estado_retorna_vazio() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    resultado = await fluxo.iniciar(_msg("oi"), _contexto())
    assert isinstance(resultado, Ok)
    assert resultado.valor == []
    assert not _tem_salvar_ou_limpar(resultado.valor)


@pytest.mark.asyncio
async def test_opcao_fora_de_um_dois_tres_retorna_vazio() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("9"), _contexto()))
    assert acoes == []
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_resposta_sem_lembrete_recente_avisa_nada_pendente() -> None:
    porta = PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("1"), _contexto()))
    assert acoes == [EnviarTexto(ChaveTexto("lembrete.nada_pendente"))]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_fiz_toque_1_conclui_cancela_toque_2_e_confirma() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("1"), _contexto()))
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
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_adiar_toque_1_cancela_agenda_adiado_e_confirma() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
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
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_adiar_toque_3_nao_agenda_nem_cancela() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=3)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
    assert not any(isinstance(a, Cancelar) for a in acoes)
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert EnviarTexto(ChaveTexto("lembrete.sem_mais_toques")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "adiar", "toque": 3})
    ]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_hoje_nao_encerra_cancela_e_confirma() -> None:
    porta = PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=2)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("3"), _contexto()))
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
    assert not _tem_salvar_ou_limpar(acoes)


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
    acoes = _acoes(
        await fluxo.iniciar(
            _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
            _contexto(),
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
