"""Revisão da lista pendente antes de salvar (mudança revisar-lista-pendente)."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from tests.unit.captura.test_captura import RepositorioFake

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.captura.tarefa.dominio.tarefa import Origem
from tehia.modulos.conversa.textos import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
DEPOIS = AGORA + timedelta(hours=1)
RECEBIDA = datetime(2026, 12, 11, 8, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
AMANHA = datetime.fromisoformat("2026-12-13T09:00:00-03:00")
ORIGINAIS = [
    TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3),
    TarefaExtraida(descricao="Comprar pão", quando=None, peso=1),
]
REVISADAS = [
    TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA.replace(hour=10), peso=3),
    TarefaExtraida(descricao="Comprar pão", quando=None, peso=1),
]
Chamada = tuple[str, datetime | None, list[TarefaExtraida]]
Revisao = Resultado[list[TarefaExtraida], Erro]
FALHAS: list[Revisao] = [Err(Erro("captura.limite_diario", "limite")), Ok([])]


class ExtratorFake:
    def __init__(self, revisao: Revisao) -> None:
        self._revisao = revisao
        self.chamadas: list[Chamada] = []

    async def executar(
        self,
        usuario_id: UsuarioId,
        texto: str,
        agora: datetime | None = None,
        pendentes: Sequence[TarefaExtraida] = (),
    ) -> Revisao:
        self.chamadas.append((texto, agora, list(pendentes)))
        return self._revisao if pendentes else Ok(list(ORIGINAIS))


def _contexto(agora: datetime = AGORA) -> Contexto:
    usuario = UsuarioContexto(
        id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
    )
    return Contexto(usuario=usuario, agora=agora, id_entrada="m1", flags={})


def _msg(texto: str, encaminhada: bool = False, tipo: str = "texto") -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m1",
        remetente="destino-de-teste",
        tipo=tipo,
        texto=texto,
        encaminhada=encaminhada,
        recebida_em=RECEBIDA.isoformat(),
    )


def _acoes(resultado: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return list(resultado.valor)


def _estado(acoes: list[Acao]) -> EstadoConversa:
    (salvo,) = [a for a in acoes if isinstance(a, SalvarEstado)]
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=salvo.fluxo,
        passo=salvo.passo,
        dados=salvo.dados,
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _chaves(acoes: list[Acao]) -> list[str]:
    return [a.chave for a in acoes if isinstance(a, EnviarTexto)]


def _pergunta(acoes: list[Acao]) -> Perguntar:
    (pergunta,) = [a for a in acoes if isinstance(a, Perguntar)]
    return pergunta


class Conversa:
    def __init__(self, revisao: Revisao | None = None, encaminhada: bool = False) -> None:
        self.extrator = ExtratorFake(revisao if revisao is not None else Ok(list(REVISADAS)))
        self.repo = RepositorioFake()
        self.fluxo = FluxoCaptura(self.extrator, self.repo)
        self.encaminhada = encaminhada
        self.estado: EstadoConversa

    async def iniciar(self) -> None:
        entrada = _msg("lista do dia", self.encaminhada)
        self.estado = _estado(_acoes(await self.fluxo.iniciar(entrada, _contexto())))

    async def enviar(self, entrada: Entrada, agora: datetime = DEPOIS) -> list[Acao]:
        acoes = _acoes(await self.fluxo.tratar(entrada, self.estado, _contexto(agora)))
        if any(isinstance(a, SalvarEstado) for a in acoes):
            self.estado = _estado(acoes)
        return acoes

    def salvas(self) -> list[tuple[str, datetime | None, Origem]]:
        (criada,) = self.repo.criadas
        return [(t.texto, t.quando, t.origem) for t in criada[1]]


async def _conversa(revisao: Revisao | None = None, encaminhada: bool = False) -> Conversa:
    conversa = Conversa(revisao, encaminhada)
    await conversa.iniciar()
    return conversa


# Caminhos até cada passo que aceita correção da lista.
CAMINHOS: dict[str, tuple[str, ...]] = {
    "confirmacao": (),
    "mudar": ("2",),
    "peso_tarefa": ("4",),
    "peso_valor": ("4", "1"),
}


@pytest.mark.asyncio
@pytest.mark.parametrize("caminho", list(CAMINHOS))
async def test_correcao_vai_com_a_lista_e_pede_nova_confirmacao(caminho: str) -> None:
    conversa = await _conversa()
    for passo in CAMINHOS[caminho]:
        await conversa.enviar(_msg(passo))
    acoes = await conversa.enviar(_msg("dentista às 10:00 por favor"))
    assert conversa.extrator.chamadas[-1] == ("dentista às 10:00 por favor", None, ORIGINAIS)
    assert conversa.repo.criadas == []
    assert conversa.estado.passo == "confirmacao"
    assert "10:00" in _pergunta(acoes).variaveis["resumo"]
    assert _pergunta(acoes).expira_em == DEPOIS + timedelta(hours=12)


@pytest.mark.asyncio
@pytest.mark.parametrize("resposta", ["1", "sim", "pode salvar"])
async def test_confirmar_salva_a_lista_revisada(resposta: str) -> None:
    conversa = await _conversa()
    await conversa.enviar(_msg("dentista às 10:00 por favor"))
    await conversa.enviar(_msg(resposta))
    assert conversa.salvas()[0][1] == REVISADAS[0].quando
    assert len(conversa.extrator.chamadas) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("revisao", FALHAS)
@pytest.mark.parametrize("caminho", list(CAMINHOS))
async def test_falha_ou_vazio_preserva_a_lista_e_o_prazo(revisao: Revisao, caminho: str) -> None:
    conversa = await _conversa(revisao)
    for passo in CAMINHOS[caminho]:
        await conversa.enviar(_msg(passo))
    acoes = await conversa.enviar(_msg("muda alguma coisa aí"))
    assert _chaves(acoes) == ["captura.nao_ajustei"]
    assert LimparEstado() not in acoes
    assert _pergunta(acoes).chave == "captura.confirmar"
    assert _pergunta(acoes).expira_em == AGORA + timedelta(hours=12)
    assert conversa.estado.passo == "confirmacao"
    await conversa.enviar(_msg("1"))
    assert [s[:2] for s in conversa.salvas()] == [(t.descricao, t.quando) for t in ORIGINAIS]


@pytest.mark.asyncio
async def test_mudar_guarda_a_lista_e_pergunta_o_que_mudar() -> None:
    conversa = await _conversa()
    acoes = await conversa.enviar(_msg("2"))
    assert _chaves(acoes) == ["captura.o_que_mudar"]
    assert conversa.estado.passo == "aguardando_texto"
    assert conversa.estado.dados["n"] == 2
    for chave in ("captura.o_que_mudar", "captura.nao_ajustei"):
        assert isinstance(Textos.carregar().renderizar(chave, {}), Ok)


@pytest.mark.asyncio
async def test_ajuste_curto_depois_de_mudar_vai_a_ia() -> None:
    conversa = await _conversa()
    await conversa.enviar(_msg("2"))
    await conversa.enviar(_msg("sem pão"))
    assert conversa.extrator.chamadas[-1] == ("sem pão", None, ORIGINAIS)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "entrada", [_msg("1"), _msg("sim"), RespostaOpcao(opcao_id="1", texto="Salvar")]
)
async def test_confirmar_depois_de_mudar_salva_sem_ia(entrada: Entrada) -> None:
    conversa = await _conversa()
    await conversa.enviar(_msg("2"))
    await conversa.enviar(entrada)
    assert len(conversa.salvas()) == 2
    assert len(conversa.extrator.chamadas) == 1


@pytest.mark.asyncio
async def test_numero_fora_das_opcoes_depois_de_mudar_repete_sem_ia() -> None:
    conversa = await _conversa()
    await conversa.enviar(_msg("2"))
    acoes = await conversa.enviar(_msg("11"))
    assert _pergunta(acoes).chave == "captura.confirmar"
    assert len(conversa.extrator.chamadas) == 1


@pytest.mark.asyncio
async def test_mensagem_vazia_depois_de_mudar_repete_a_pergunta_com_a_lista() -> None:
    conversa = await _conversa()
    await conversa.enviar(_msg("2"))
    acoes = await conversa.enviar(_msg("  "))
    assert _chaves(acoes) == ["captura.o_que_mudar"]
    assert conversa.estado.dados["n"] == 2
    assert len(conversa.extrator.chamadas) == 1


@pytest.mark.asyncio
async def test_ajuste_depois_de_mudar_respeita_a_expiracao() -> None:
    conversa = await _conversa()
    await conversa.enviar(_msg("2"))
    acoes = await conversa.enviar(_msg("sem pão"), AGORA + timedelta(hours=12))
    assert _chaves(acoes) == ["captura.expirada"]
    assert LimparEstado() in acoes
    assert len(conversa.extrator.chamadas) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("caminho", ["confirmacao", "peso_tarefa", "peso_valor"])
@pytest.mark.parametrize("resposta", ["sim pode salvar", "sim", "9"])
async def test_confirmacao_e_numero_nunca_vao_a_ia(caminho: str, resposta: str) -> None:
    conversa = await _conversa()
    for passo in CAMINHOS[caminho]:
        await conversa.enviar(_msg(passo))
    for _ in range(3):
        if conversa.repo.criadas:
            break
        await conversa.enviar(_msg(resposta))
    assert len(conversa.extrator.chamadas) == 1


@pytest.mark.asyncio
async def test_lista_encaminhada_continua_encaminhada() -> None:
    conversa = await _conversa(encaminhada=True)
    acoes = await conversa.enviar(_msg("dentista às 10:00 por favor"))
    assert conversa.extrator.chamadas[-1][1] is None
    assert _pergunta(acoes).chave == "captura.encaminhada.confirmar"
    await conversa.enviar(_msg("1"))
    assert {s[2] for s in conversa.salvas()} == {Origem.ENCAMINHADA}


@pytest.mark.asyncio
async def test_correcao_encaminhada_usa_recebida_em_e_marca_a_lista() -> None:
    conversa = await _conversa()
    acoes = await conversa.enviar(_msg("dentista às 10", encaminhada=True))
    assert conversa.extrator.chamadas[-1] == ("dentista às 10", RECEBIDA, ORIGINAIS)
    assert _pergunta(acoes).chave == "captura.encaminhada.confirmar"
