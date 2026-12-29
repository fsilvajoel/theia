from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from tehia.modulos.comandos.fluxos.ajuda import FluxoAjuda
from tehia.modulos.comandos.fluxos.apagar import FluxoApagar
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    EsquecerUsuario,
    LimparEstado,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())


class ApagarFake:
    def __init__(self, resultado: Resultado[None, list[Erro]] | None = None) -> None:
        self._resultado: Resultado[None, list[Erro]] = (
            resultado if resultado is not None else Ok(None)
        )
        self.chamadas: list[UsuarioId] = []

    async def __call__(self, usuario_id: UsuarioId) -> Resultado[None, list[Erro]]:
        self.chamadas.append(usuario_id)
        return self._resultado


def _contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
        ),
        agora=AGORA,
        id_entrada="m1",
        flags={},
    )


def _estado() -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="apagar",
        passo="confirmacao",
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=1),
    )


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


def _acoes(r: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(r, Ok)
    return list(r.valor)


def _chaves(lista: list[Acao]) -> list[str]:
    return [a.chave for a in lista if isinstance(a, EnviarTexto)]


@pytest.mark.asyncio
async def test_iniciar_pergunta_com_duas_opcoes_sem_apagar() -> None:
    apagar = ApagarFake()
    acoes = _acoes(await FluxoApagar(apagar).iniciar(_msg("apagar"), _contexto()))
    perguntas = [a for a in acoes if isinstance(a, Perguntar)]
    assert len(perguntas) == 1
    assert perguntas[0].fluxo == "apagar"
    assert perguntas[0].chave == "comandos.apagar.pergunta"
    assert perguntas[0].opcoes == (
        "comandos.apagar.opcao_apagar",
        "comandos.apagar.opcao_cancelar",
    )
    assert any(isinstance(a, SalvarEstado) and a.passo == "confirmacao" for a in acoes)
    assert apagar.chamadas == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "entrada",
    [_msg("1"), _msg(" 1 "), RespostaOpcao(opcao_id="1", texto="Apagar tudo")],
)
async def test_um_apaga_e_limpa_estado(entrada: MensagemRecebida | RespostaOpcao) -> None:
    apagar = ApagarFake()
    acoes = _acoes(await FluxoApagar(apagar).tratar(entrada, _estado(), _contexto()))
    assert apagar.chamadas == [USUARIO_ID]
    assert LimparEstado() in acoes
    assert EsquecerUsuario() in acoes
    assert _chaves(acoes) == ["comandos.apagar.concluido"]


@pytest.mark.asyncio
async def test_dois_cancela_sem_apagar() -> None:
    apagar = ApagarFake()
    acoes = _acoes(await FluxoApagar(apagar).tratar(_msg("2"), _estado(), _contexto()))
    assert apagar.chamadas == []
    assert LimparEstado() in acoes
    assert _chaves(acoes) == ["comandos.apagar.cancelado"]


@pytest.mark.asyncio
@pytest.mark.parametrize("texto", ["sim", "apagar", "ok", "3", "", "11"])
async def test_outra_resposta_nunca_apaga_e_repete_a_pergunta(texto: str) -> None:
    apagar = ApagarFake()
    acoes = _acoes(await FluxoApagar(apagar).tratar(_msg(texto), _estado(), _contexto()))
    assert apagar.chamadas == []
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert LimparEstado() not in acoes


@pytest.mark.asyncio
async def test_falha_ao_apagar_propaga_erro_sem_mensagem_de_sucesso() -> None:
    apagar = ApagarFake(Err([Erro(codigo="x", mensagem="falhou")]))
    resultado = await FluxoApagar(apagar).tratar(_msg("1"), _estado(), _contexto())
    assert isinstance(resultado, Err)


@pytest.mark.asyncio
async def test_ajuda_lista_os_comandos_em_um_texto() -> None:
    acoes = _acoes(await FluxoAjuda().iniciar(_msg("ajuda"), _contexto()))
    assert acoes == [EnviarTexto(ChaveTexto("comandos.ajuda.lista"))]


def test_ajuda_cita_os_quatro_comandos() -> None:
    textos = Textos.carregar()
    renderizado = textos.renderizar(ChaveTexto("comandos.ajuda.lista"))
    assert isinstance(renderizado, Ok)
    corpo = renderizado.valor
    for comando in ("APAGAR", "PAUSAR", "VOLTAR", "AJUDA"):
        assert comando in corpo


_CHAVES_DA_AJUDA = (
    "comandos.ajuda.lista",
    "comandos.ajuda.lista_com_desafio",
    "comandos.ajuda.lista_jogo_unico",
    "comandos.ajuda.lista_com_desafio_jogo_unico",
)


@pytest.mark.parametrize("chave", _CHAVES_DA_AJUDA)
def test_ajuda_comeca_ensinando_a_anotar(chave: str) -> None:
    corpo = _corpo_da_ajuda(chave)
    primeira = corpo.split("\n")[0]
    assert primeira == "Para anotar, é só escrever: ligar pro dentista amanhã às 10h."


@pytest.mark.parametrize("chave", _CHAVES_DA_AJUDA)
def test_ajuda_mostra_lista_antes_de_apagar(chave: str) -> None:
    corpo = _corpo_da_ajuda(chave)
    assert corpo.index("LISTA: mostra as suas tarefas.") < corpo.index("APAGAR:")


@pytest.mark.parametrize("chave", _CHAVES_DA_AJUDA)
def test_ajuda_cita_tira_com_o_nome(chave: str) -> None:
    assert "TIRA e o nome: tira uma tarefa da lista." in _corpo_da_ajuda(chave)


@pytest.mark.parametrize(
    "chave",
    [
        "comandos.ajuda.lista_jogo_unico",
        "comandos.ajuda.lista_com_desafio_jogo_unico",
    ],
)
def test_ajuda_do_jogo_unico_mantem_progresso_e_sem_resumo(chave: str) -> None:
    corpo = _corpo_da_ajuda(chave)
    assert "PROGRESSO: mostra seus dias ativos." in corpo
    assert "SEM RESUMO: desliga o resumo do fim do dia." in corpo


@pytest.mark.parametrize(
    "chave",
    ["comandos.ajuda.lista_com_desafio", "comandos.ajuda.lista_com_desafio_jogo_unico"],
)
def test_ajuda_com_desafio_mantem_o_desafio(chave: str) -> None:
    assert "DESAFIO: mostra o seu desafio e marca o dia." in _corpo_da_ajuda(chave)


@pytest.mark.parametrize("chave", ["comandos.ajuda.lista", "comandos.ajuda.lista_jogo_unico"])
def test_ajuda_sem_desafio_nao_cita_desafio(chave: str) -> None:
    assert "DESAFIO:" not in _corpo_da_ajuda(chave)


def _corpo_da_ajuda(chave: str) -> str:
    renderizado = Textos.carregar().renderizar(ChaveTexto(chave))
    assert isinstance(renderizado, Ok)
    return renderizado.valor
