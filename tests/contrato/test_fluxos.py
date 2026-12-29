"""MC-20: contrato de todo fluxo do registro, explorado por simulação das transições."""

from collections import deque
from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest

from tehia.modulos._referencia.fluxo_exemplo.fluxo import FluxoNotaRapida
from tehia.modulos.comandos.fluxos.ajuda import FluxoAjuda
from tehia.modulos.comandos.fluxos.apagar import FluxoApagar
from tehia.modulos.comandos.fluxos.pausar import FluxoPausar
from tehia.modulos.comandos.fluxos.voltar import FluxoVoltar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.fluxos.onboarding import FluxoOnboarding
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, StatusUsuario, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa, validar_dados
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado
from tests.fakes.consent import FakeRecordConsent
from tests.fakes.turmas import reservar_vaga_livre

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
MAX_ESTADOS = 200
STATUS: tuple[StatusUsuario, ...] = ("novo", "em_cadastro", "ativo", "pausado")
TEXTOS_ENTRADA = ("1", "2", "3", "pular", "Maria", "08:00", "25:99", "abc", "")


async def _criar_nota(usuario_id: UsuarioId, texto: str) -> Resultado[None, list[Erro]]:
    return Ok(None)


async def _apagar(usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
    return Ok(None)


async def _concluir(
    usuario_id: UsuarioId, nome: str, checkin: time, consentiu_em: datetime
) -> Resultado[None, list[Erro]]:
    return Ok(None)


def _montar_registro() -> RegistroFluxos:
    """Todos os fluxos existentes; use cases injetados são stubs que sempre têm sucesso."""
    return RegistroFluxos(
        [
            FluxoNotaRapida(_criar_nota),
            FluxoOnboarding(_concluir, reservar_vaga_livre, FakeRecordConsent()),
            FluxoPausar(),
            FluxoVoltar(),
            FluxoApagar(_apagar),
            FluxoAjuda(),
        ]
    )


REGISTRO = _montar_registro()
TEXTOS = Textos.carregar()


def _contexto(status: StatusUsuario) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status=status, fuso="America/Sao_Paulo", destino="5511999999999"
        ),
        agora=AGORA,
        id_entrada="msg-1",
        flags={},
    )


def _mensagem(texto: str) -> Entrada:
    return MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente="5511999999999",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _entradas() -> list[Entrada]:
    entradas: list[Entrada] = [_mensagem(texto) for texto in TEXTOS_ENTRADA]
    entradas.append(RespostaOpcao(opcao_id="1", texto="Sim"))
    entradas.append(RespostaOpcao(opcao_id="2", texto="Não"))
    return entradas


def _estado(fluxo: str, salvo: SalvarEstado) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=fluxo,
        passo=salvo.passo,
        dados=dict(salvo.dados),
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


async def _acoes_alcancaveis(nome: str) -> list[Acao]:
    """Explora iniciar e tratar com entradas variadas, seguindo cada SalvarEstado."""
    fluxo = REGISTRO.obter(nome)
    assert fluxo is not None
    acoes: list[Acao] = []
    fila: deque[EstadoConversa] = deque()
    vistos: set[tuple[str, tuple[tuple[str, str | int | bool | None], ...]]] = set()

    def registrar(novas: list[Acao]) -> None:
        acoes.extend(novas)
        for acao in novas:
            if isinstance(acao, SalvarEstado):
                estado = _estado(nome, acao)
                chave = (estado.passo, tuple(sorted(estado.dados.items())))
                if chave not in vistos and len(vistos) < MAX_ESTADOS:
                    vistos.add(chave)
                    fila.append(estado)

    entradas = _entradas()
    for status in STATUS:
        contexto = _contexto(status)
        for entrada in entradas:
            resultado = await fluxo.iniciar(entrada, contexto)
            assert isinstance(resultado, Ok), f"{nome}.iniciar falhou com status={status}"
            registrar(resultado.valor)
    while fila:
        estado = fila.popleft()
        for entrada in entradas:
            resultado = await fluxo.tratar(entrada, estado, _contexto("ativo"))
            if isinstance(resultado, Err):
                continue
            registrar(resultado.valor)
    return acoes


def _chaves(acao: Acao) -> list[ChaveTexto]:
    if isinstance(acao, EnviarTexto):
        return [acao.chave]
    if isinstance(acao, Perguntar):
        return [acao.chave, *acao.opcoes]
    return []


def test_registro_tem_fluxos_e_nomes_unicos() -> None:
    nomes = REGISTRO.nomes
    assert len(nomes) >= 6
    assert len(set(nomes)) == len(nomes)
    for nome in nomes:
        fluxo = REGISTRO.obter(nome)
        assert fluxo is not None
        assert fluxo.nome == nome


@pytest.mark.parametrize("nome", REGISTRO.nomes)
async def test_fluxo_respeita_o_contrato(nome: str) -> None:
    acoes = await _acoes_alcancaveis(nome)
    assert acoes, f"{nome}: nenhuma ação produzida"
    disponiveis = TEXTOS.chaves()

    for acao in acoes:
        for chave in _chaves(acao):
            assert chave in disponiveis, f"{nome}: ChaveTexto ausente no pt_br.toml: {chave}"
        if isinstance(acao, SalvarEstado):
            assert acao.fluxo == nome, f"{nome}: SalvarEstado.fluxo={acao.fluxo}"
            assert isinstance(validar_dados(acao.dados), Ok), f"{nome}: dados inválidos"
        if isinstance(acao, Perguntar):
            assert acao.fluxo == nome, f"{nome}: Perguntar.fluxo={acao.fluxo}"
            assert 2 <= len(acao.opcoes) <= 4, f"{nome}: {len(acao.opcoes)} opções"
