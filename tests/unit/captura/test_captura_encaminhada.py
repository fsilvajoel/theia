"""Captura de mensagem encaminhada (FL-15).

Encaminhada sempre pede confirmação, o "agora" do prompt é o
``recebida_em``, a confirmação mostra a data absoluta e a tarefa nasce
com origem ``encaminhada`` — sem guardar o texto original em lugar nenhum.
"""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio

from tehia.modulos.captura.casos_de_uso.extrair_tarefas import ExtrairTarefas
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    Origem,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.modulos.conversa.textos import Textos
from tehia.shared.conversa.acoes import Acao, Agendar, Perguntar, SalvarEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Ok, Resultado

USUARIO_ID = UsuarioId(uuid4())
RECEBIDA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)  # 09:00 em São Paulo
PROCESSAMENTO = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
AMANHA = datetime.fromisoformat("2026-12-13T09:00:00-03:00")  # amanhã da recebida
ORIGINAL = "amanha as 9h ligar para o dentista xyzoriginalunico"
EPOCH_RECEBIDA = str(int(RECEBIDA.timestamp()))


class ExtratorFake:
    def __init__(self, tarefas: list[TarefaExtraida]) -> None:
        self._tarefas = tarefas
        self.chamadas: list[tuple[UsuarioId, str, datetime | None]] = []

    async def executar(
        self, usuario_id: UsuarioId, texto: str, agora: datetime | None = None
    ) -> Resultado[list[TarefaExtraida], Erro]:
        self.chamadas.append((usuario_id, texto, agora))
        return Ok(list(self._tarefas))


class IaFake:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.prompts.append(prompt)
        return Ok(
            {
                "tarefas": [
                    {
                        "descricao": "Ligar para o dentista",
                        "quando": "2026-12-13T09:00:00-03:00",
                        "peso": 3,
                    }
                ]
            }
        )

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return Ok(intencoes[0])


class RepositorioFake:
    def __init__(self) -> None:
        self.criadas: list[tuple[UsuarioId, list[NovaTarefa], datetime]] = []

    async def criar(
        self, usuario_id: UsuarioId, tarefas: Sequence[NovaTarefa], agora: datetime
    ) -> list[Tarefa]:
        self.criadas.append((usuario_id, list(tarefas), agora))
        return [
            Tarefa(
                id=TarefaId(uuid4()),
                usuario_id=usuario_id,
                texto=t.texto,
                origem=t.origem,
                status=StatusTarefa.PENDENTE,
                peso=t.peso,
                quando=t.quando,
                criada_em=agora,
            )
            for t in tarefas
        ]

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None:
        return None

    async def listar_pendentes(self, usuario_id: UsuarioId) -> list[Tarefa]:
        return []

    async def marcar_status(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, status: StatusTarefa
    ) -> bool:
        return False


def _tarefas() -> list[TarefaExtraida]:
    return [TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3)]


def _fluxo() -> tuple[FluxoCaptura, ExtratorFake, RepositorioFake]:
    extrator = ExtratorFake(_tarefas())
    repo = RepositorioFake()
    return FluxoCaptura(extrator, repo), extrator, repo


def _contexto(agora: datetime = PROCESSAMENTO) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
        ),
        agora=agora,
        id_entrada="m1",
        flags={},
    )


def _msg(texto: str = ORIGINAL, recebida_em: str = RECEBIDA.isoformat()) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente="destino-de-teste",
        tipo="texto",
        texto=texto,
        encaminhada=True,
        recebida_em=recebida_em,
    )


def _acoes(resultado: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return resultado.valor


def _salvo(acoes: list[Acao]) -> SalvarEstado:
    encontrados = [a for a in acoes if isinstance(a, SalvarEstado)]
    assert len(encontrados) == 1
    return encontrados[0]


def _estado(de: SalvarEstado) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=de.fluxo,
        passo=de.passo,
        dados=de.dados,
        atualizado_em=PROCESSAMENTO,
        expira_em=PROCESSAMENTO + timedelta(hours=24),
    )


async def _iniciar(
    fluxo: FluxoCaptura, recebida_em: str = RECEBIDA.isoformat()
) -> tuple[list[Acao], SalvarEstado]:
    acoes = _acoes(await fluxo.iniciar(_msg(recebida_em=recebida_em), _contexto()))
    return acoes, _salvo(acoes)


@pytest.mark.asyncio
async def test_encaminhada_com_uma_tarefa_pergunta_antes_de_qualquer_gravacao() -> None:
    fluxo, _, repo = _fluxo()
    acoes, salvo = await _iniciar(fluxo)
    perguntas = [a for a in acoes if isinstance(a, Perguntar)]
    assert len(perguntas) == 1
    assert perguntas[0].chave == "captura.encaminhada.confirmar"
    assert perguntas[0].opcoes == (
        "captura.opcao_salvar",
        "captura.opcao_mudar",
        "captura.opcao_mudar_peso",
        "captura.opcao_descartar",
    )
    assert salvo.passo == "confirmacao"
    assert salvo.dados["origem"] == Origem.ENCAMINHADA.value
    assert repo.criadas == []


@pytest.mark.asyncio
@pytest.mark.parametrize("recebida_em", [RECEBIDA.isoformat(), EPOCH_RECEBIDA])
async def test_agora_do_extrator_e_recebida_em_e_nao_o_processamento(recebida_em: str) -> None:
    fluxo, extrator, _ = _fluxo()
    await _iniciar(fluxo, recebida_em)
    assert extrator.chamadas == [(USUARIO_ID, ORIGINAL, RECEBIDA)]
    assert extrator.chamadas[0][2] != PROCESSAMENTO


@pytest.mark.asyncio
async def test_prompt_do_caso_de_uso_real_usa_recebida_em_e_nao_o_relogio() -> None:
    ia = IaFake()
    caso = ExtrairTarefas(ia, FakeConfiguracao({}), FakeEventos(), FakeRelogio(PROCESSAMENTO))
    resultado = await caso.executar(USUARIO_ID, ORIGINAL, RECEBIDA)
    assert isinstance(resultado, Ok)
    assert "2026-12-12T09:00:00-03:00" in ia.prompts[0]
    assert "2026-12-20T09:00:00-03:00" not in ia.prompts[0]


@pytest.mark.asyncio
async def test_confirmacao_mostra_data_absoluta_do_amanha_no_fuso_da_pessoa() -> None:
    fluxo, _, _ = _fluxo()
    acoes, _ = await _iniciar(fluxo)
    resumo = [a for a in acoes if isinstance(a, Perguntar)][0].variaveis["resumo"]
    assert "Ligar para o dentista" in resumo
    assert "13/12 às 09:00" in resumo
    assert "amanhã" not in resumo.lower()
    textos = Textos.carregar()
    renderizado = textos.renderizar("captura.encaminhada.confirmar", {"resumo": resumo})
    assert isinstance(renderizado, Ok)
    assert "13/12 às 09:00" in renderizado.valor


@pytest.mark.asyncio
async def test_salva_com_origem_encaminhada_sem_texto_original_no_repo_e_no_estado() -> None:
    fluxo, _, repo = _fluxo()
    acoes, salvo = await _iniciar(fluxo)
    estado_falso = _estado(salvo)
    dado_salvo: DadosEstado = salvo.dados
    finais = _acoes(await fluxo.tratar(_msg("1"), estado_falso, _contexto()))
    assert len(repo.criadas) == 1
    novas = repo.criadas[0][1]
    assert [(n.texto, n.origem, n.peso, n.quando) for n in novas] == [
        ("Ligar para o dentista", Origem.ENCAMINHADA, 3, AMANHA)
    ]
    assert any(isinstance(a, Agendar) for a in finais)
    assert "xyzoriginalunico" not in repr(repo.criadas)
    assert "xyzoriginalunico" not in repr(dado_salvo)
    assert "xyzoriginalunico" not in repr(acoes)
    assert "xyzoriginalunico" not in repr(finais)


@pytest.mark.asyncio
async def test_fluxo_completo_real_usa_recebida_em_e_nao_guarda_original() -> None:
    ia = IaFake()
    caso = ExtrairTarefas(ia, FakeConfiguracao({}), FakeEventos(), FakeRelogio(PROCESSAMENTO))
    repo = RepositorioFake()
    fluxo = FluxoCaptura(caso, repo)
    acoes, salvo = await _iniciar(fluxo)
    assert "2026-12-12T09:00:00-03:00" in ia.prompts[0]
    assert "2026-12-20T09:00:00-03:00" not in ia.prompts[0]
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert repo.criadas == []
    await fluxo.tratar(_msg("1"), _estado(salvo), _contexto())
    assert {n.origem for n in repo.criadas[0][1]} == {Origem.ENCAMINHADA}
    assert "xyzoriginalunico" not in repr(repo.criadas)
    assert "xyzoriginalunico" not in repr(salvo.dados)


def test_textos_encaminhada_existem_e_nao_citam_saude_nem_tdah() -> None:
    textos = Textos.carregar()
    chaves = sorted(c for c in textos.chaves() if c.startswith("captura.encaminhada."))
    assert chaves == ["captura.encaminhada.confirmar"]
    renderizado = textos.renderizar(
        "captura.encaminhada.confirmar", {"resumo": "1. Ligar para o dentista (13/12 às 09:00)"}
    )
    assert isinstance(renderizado, Ok)
    for palavra in ("saúde", "TDAH", "diagnóstico", "remédio", "humor"):
        assert palavra.lower() not in renderizado.valor.lower()


@pytest.mark.asyncio
async def test_limite_e_evento_de_custo_seguem_o_relogio_do_processamento() -> None:
    eventos = FakeEventos()
    caso = ExtrairTarefas(
        IaFake(),
        FakeConfiguracao({"captura.ia_limite_diario": "1"}),
        eventos,
        FakeRelogio(PROCESSAMENTO),
    )
    assert isinstance(await caso.executar(USUARIO_ID, ORIGINAL, RECEBIDA), Ok)
    # Outra encaminhada "recebida" em outro dia conta no mesmo dia de processamento.
    outra = await caso.executar(USUARIO_ID, ORIGINAL, RECEBIDA - timedelta(days=3))
    assert not isinstance(outra, Ok)
    assert [e.ocorrido_em for e in eventos.registrados] == [PROCESSAMENTO, PROCESSAMENTO]
