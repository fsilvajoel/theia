from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    Origem,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)  # 09:00 em São Paulo
USUARIO_ID = UsuarioId(uuid4())
ORIGINAL = "preciso ligar pro dentista amanha as 9h xyzoriginalunico"
AMANHA = datetime.fromisoformat("2026-12-13T09:00:00-03:00")


class ExtratorFake:
    def __init__(self, resultado: Resultado[list[TarefaExtraida], Erro]) -> None:
        self._resultado = resultado
        self.chamadas: list[tuple[UsuarioId, str]] = []

    async def executar(
        self,
        usuario_id: UsuarioId,
        texto: str,
        agora: datetime | None = None,
        pendentes: Sequence[TarefaExtraida] = (),
    ) -> Resultado[list[TarefaExtraida], Erro]:
        self.chamadas.append((usuario_id, texto))
        return self._resultado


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

    async def discard_pending(self, usuario_id: UsuarioId, tarefa_id: TarefaId) -> bool:
        return False


def _tarefas() -> list[TarefaExtraida]:
    return [
        TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3),
        TarefaExtraida(descricao="Comprar pão", quando=None, peso=1),
    ]


def _fluxo(
    tarefas: list[TarefaExtraida] | None = None, erro: bool = False
) -> tuple[FluxoCaptura, ExtratorFake, RepositorioFake]:
    resultado: Resultado[list[TarefaExtraida], Erro] = (
        Err(Erro("captura.ia_falhou", "falhou"))
        if erro
        else Ok(tarefas if tarefas is not None else _tarefas())
    )
    extrator = ExtratorFake(resultado)
    repo = RepositorioFake()
    return FluxoCaptura(extrator, repo), extrator, repo


def _contexto(agora: datetime = AGORA) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
        ),
        agora=agora,
        id_entrada="m1",
        flags={},
    )


def _estado(passo: str, dados: DadosEstado) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="captura",
        passo=passo,
        dados=dados,
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _msg(texto: str, tipo: str = "texto") -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente="destino-de-teste",
        tipo=tipo,
        texto=texto,
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )


def _acoes(r: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(r, Ok)
    return list(r.valor)


def _chaves(lista: list[Acao]) -> list[str]:
    return [a.chave for a in lista if isinstance(a, EnviarTexto)]


def _salvo(lista: list[Acao]) -> SalvarEstado:
    encontrados = [a for a in lista if isinstance(a, SalvarEstado)]
    assert len(encontrados) == 1
    return encontrados[0]


async def _confirmacao(
    fluxo: FluxoCaptura, tipo: str = "texto"
) -> tuple[list[Acao], EstadoConversa]:
    acoes = _acoes(await fluxo.iniciar(_msg(ORIGINAL, tipo), _contexto()))
    salvo = _salvo(acoes)
    return acoes, _estado(salvo.passo, salvo.dados)


@pytest.mark.asyncio
async def test_iniciar_extrai_e_pergunta_com_quatro_opcoes_e_12_horas() -> None:
    fluxo, extrator, repo = _fluxo()
    acoes, _ = await _confirmacao(fluxo)
    assert extrator.chamadas == [(USUARIO_ID, ORIGINAL)]
    perguntas = [a for a in acoes if isinstance(a, Perguntar)]
    assert len(perguntas) == 1
    pergunta = perguntas[0]
    assert pergunta.fluxo == "captura"
    assert pergunta.chave == "captura.confirmar"
    assert pergunta.opcoes == (
        "captura.opcao_salvar",
        "captura.opcao_mudar",
        "captura.opcao_mudar_peso",
        "captura.opcao_descartar",
    )
    assert pergunta.expira_em == AGORA + timedelta(hours=12)
    assert _salvo(acoes).passo == "confirmacao"
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_pergunta_mostra_data_absoluta_no_fuso_do_usuario() -> None:
    fluxo, _, _ = _fluxo()
    acoes, _ = await _confirmacao(fluxo)
    resumo = [a for a in acoes if isinstance(a, Perguntar)][0].variaveis["resumo"]
    assert "Ligar para o dentista" in resumo
    assert "Comprar pão" in resumo
    assert "13/12" in resumo
    assert "09:00" in resumo


@pytest.mark.asyncio
async def test_texto_original_nunca_vai_para_estado_nem_pergunta() -> None:
    fluxo, _, _ = _fluxo()
    acoes, _ = await _confirmacao(fluxo)
    assert "xyzoriginalunico" not in repr(acoes)


@pytest.mark.asyncio
async def test_extracao_com_erro_nao_pergunta_e_limpa() -> None:
    fluxo, _, repo = _fluxo(erro=True)
    acoes = _acoes(await fluxo.iniciar(_msg(ORIGINAL), _contexto()))
    assert not any(isinstance(a, Perguntar) for a in acoes)
    assert not any(isinstance(a, SalvarEstado) for a in acoes)
    assert LimparEstado() in acoes
    assert _chaves(acoes) == ["captura.nao_entendi"]
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_extracao_vazia_tambem_nao_pergunta() -> None:
    fluxo, _, _ = _fluxo(tarefas=[])
    acoes = _acoes(await fluxo.iniciar(_msg(ORIGINAL), _contexto()))
    assert not any(isinstance(a, Perguntar) for a in acoes)
    assert _chaves(acoes) == ["captura.sem_tarefa"]


@pytest.mark.asyncio
@pytest.mark.parametrize("texto", ["sim", "Sim!", "pode salvar", "Pode salvar.", "Isso mesmo"])
async def test_frase_curta_de_confirmacao_salva(texto: str) -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(_msg(texto), estado, _contexto()))
    assert len(repo.criadas) == 1
    assert _chaves(acoes) == ["captura.salvo"]


@pytest.mark.asyncio
async def test_pode_salvar_com_correcao_nao_salva_direto() -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    await fluxo.tratar(
        _msg("Dentista às 10:20 e comprar pão às 8:45. Pode salvar"), estado, _contexto()
    )
    assert repo.criadas == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "entrada",
    [_msg("1"), _msg(" 1 "), RespostaOpcao(opcao_id="1", texto="Salvar")],
)
async def test_salvar_persiste_agenda_e_limpa(
    entrada: MensagemRecebida | RespostaOpcao,
) -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(entrada, estado, _contexto()))
    assert len(repo.criadas) == 1
    usuario, novas, agora = repo.criadas[0]
    assert usuario == USUARIO_ID
    assert agora == AGORA
    assert [(n.texto, n.origem, n.peso, n.quando) for n in novas] == [
        ("Ligar para o dentista", Origem.TEXTO, 3, AMANHA),
        ("Comprar pão", Origem.TEXTO, 1, None),
    ]
    agendamentos = [a for a in acoes if isinstance(a, Agendar)]
    assert len(agendamentos) == 1  # só a tarefa com data tem toque
    assert agendamentos[0].quando == AMANHA
    assert agendamentos[0].fluxo == "lembrete"
    assert agendamentos[0].tipo == "lembrete.toque"
    assert agendamentos[0].dados["toque"] == 1
    assert agendamentos[0].dados["devido_em"] == AMANHA.isoformat()
    assert LimparEstado() in acoes
    assert _chaves(acoes) == ["captura.salvo"]


@pytest.mark.asyncio
async def test_audio_transcrito_salva_com_origem_audio() -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo, tipo="audio")
    await fluxo.tratar(_msg("1"), estado, _contexto())
    assert {n.origem for n in repo.criadas[0][1]} == {Origem.AUDIO}


@pytest.mark.asyncio
async def test_chave_do_agendamento_e_unica_por_tarefa() -> None:
    dois = [
        TarefaExtraida(descricao="A", quando=AMANHA, peso=1),
        TarefaExtraida(descricao="B", quando=AMANHA, peso=1),
    ]
    fluxo, _, _ = _fluxo(tarefas=dois)
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(_msg("1"), estado, _contexto()))
    chaves = [a.chave for a in acoes if isinstance(a, Agendar)]
    assert len(chaves) == 2
    assert len(set(chaves)) == 2


@pytest.mark.asyncio
async def test_mudar_pergunta_o_ajuste_sem_salvar() -> None:
    fluxo, extrator, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(_msg("2"), estado, _contexto()))
    assert repo.criadas == []
    assert _chaves(acoes) == ["captura.o_que_mudar"]
    assert _salvo(acoes).passo == "aguardando_texto"
    assert LimparEstado() not in acoes
    assert len(extrator.chamadas) == 1


@pytest.mark.asyncio
async def test_depois_de_mudar_o_novo_texto_e_extraido_e_confirmado() -> None:
    fluxo, extrator, _ = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(_msg("2"), estado, _contexto()))
    espera = _estado("aguardando_texto", _salvo(acoes).dados)
    novas = _acoes(await fluxo.tratar(_msg("outro texto"), espera, _contexto()))
    assert extrator.chamadas[-1] == (USUARIO_ID, "outro texto")
    assert any(isinstance(a, Perguntar) for a in novas)
    assert _salvo(novas).passo == "confirmacao"


@pytest.mark.asyncio
async def test_descartar_nao_guarda_nada() -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(_msg("3"), estado, _contexto()))
    assert repo.criadas == []
    assert LimparEstado() in acoes
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert _chaves(acoes) == ["captura.descartado"]


@pytest.mark.asyncio
@pytest.mark.parametrize("texto", ["talvez", "", "11"])
async def test_outra_resposta_repete_a_pergunta_sem_salvar(texto: str) -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(await fluxo.tratar(_msg(texto), estado, _contexto()))
    assert repo.criadas == []
    assert LimparEstado() not in acoes
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert _salvo(acoes).passo == "confirmacao"


@pytest.mark.asyncio
@pytest.mark.parametrize("entrada", [_msg("1"), RespostaOpcao(opcao_id="1", texto="Salvar")])
async def test_expirada_nao_salva_nada(entrada: MensagemRecebida | RespostaOpcao) -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    tarde = _contexto(AGORA + timedelta(hours=12))
    acoes = _acoes(await fluxo.tratar(entrada, estado, tarde))
    assert repo.criadas == []
    assert LimparEstado() in acoes
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert _chaves(acoes) == ["captura.expirada"]


@pytest.mark.asyncio
async def test_um_minuto_antes_de_expirar_ainda_salva() -> None:
    fluxo, _, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    cedo = _contexto(AGORA + timedelta(hours=12) - timedelta(minutes=1))
    await fluxo.tratar(_msg("1"), estado, cedo)
    assert len(repo.criadas) == 1


@pytest.mark.asyncio
async def test_dados_do_estado_cabem_na_validacao_do_motor() -> None:
    from tehia.shared.conversa.estado import validar_dados

    dez = [TarefaExtraida(descricao="x" * 120, quando=AMANHA, peso=5) for _ in range(10)]
    fluxo, _, _ = _fluxo(tarefas=dez)
    acoes, _ = await _confirmacao(fluxo)
    assert isinstance(validar_dados(_salvo(acoes).dados), Ok)


@pytest.mark.asyncio
async def test_passo_desconhecido_recomeca() -> None:
    fluxo, _, repo = _fluxo()
    acoes = _acoes(await fluxo.tratar(_msg("1"), _estado("inexistente", {}), _contexto()))
    assert LimparEstado() in acoes
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_frase_nova_na_confirmacao_vira_nova_captura() -> None:
    """Quem muda de assunto no meio da confirmação não fica preso na pergunta."""
    fluxo, extrator, repo = _fluxo()
    _, estado = await _confirmacao(fluxo)
    acoes = _acoes(
        await fluxo.tratar(_msg("preciso pagar a conta de luz amanha"), estado, _contexto())
    )
    assert repo.criadas == []
    assert extrator.chamadas[-1][1] == "preciso pagar a conta de luz amanha"
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert _salvo(acoes).passo == "confirmacao"


@pytest.mark.asyncio
async def test_audio_na_confirmacao_vira_nova_captura() -> None:
    fluxo, extrator, _ = _fluxo()
    _, estado = await _confirmacao(fluxo)
    await fluxo.tratar(_msg("lembrar do banco", "audio"), estado, _contexto())
    assert extrator.chamadas[-1][1] == "lembrar do banco"


@pytest.mark.asyncio
async def test_segunda_resposta_invalida_seguida_vira_nova_captura() -> None:
    fluxo, extrator, _ = _fluxo()
    _, estado = await _confirmacao(fluxo)
    primeira = _acoes(await fluxo.tratar(_msg("banco"), estado, _contexto()))
    assert len(extrator.chamadas) == 1  # repetiu a pergunta
    salvo = _salvo(primeira)
    estado2 = _estado(salvo.passo, salvo.dados)
    await fluxo.tratar(_msg("farmacia"), estado2, _contexto())
    assert extrator.chamadas[-1][1] == "farmacia"
