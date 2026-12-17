"""Testes das etapas 2 (comando) e 4 (regra) do roteador de conversa."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from re import compile
from uuid import uuid4

import pytest

from tehia.modulos.conversa.app.etapa_comando import COMANDOS_PADRAO, EtapaComando
from tehia.modulos.conversa.app.etapa_regra import EtapaRegra
from tehia.modulos.conversa.app.etapas import Decisao, EtapaFluxoAtivo
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.conversa.app.roteador import Roteador
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, RegistrarEvento, TipoEvento
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())


class FluxoFalso:
    def __init__(self, nome: str, erro: bool = False, excecao: bool = False) -> None:
        self._nome = nome
        self._erro = erro
        self._excecao = excecao
        self.chamadas_iniciar: list[Entrada] = []
        self.chamadas_tratar: list[Entrada] = []

    @property
    def nome(self) -> str:
        return self._nome

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas_iniciar.append(entrada)
        if self._excecao:
            raise RuntimeError("falha de teste")
        if self._erro:
            return Err([Erro(codigo="teste.erro", mensagem="erro")])
        return Ok([EnviarTexto(ChaveTexto(f"teste.{self._nome}.iniciou"))])

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas_tratar.append(entrada)
        return Ok([EnviarTexto(ChaveTexto(f"teste.{self._nome}.tratou"))])


class ConfigVazia:
    def get(self, chave: str) -> str | None:
        return None


def _contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-teste"
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _mensagem(texto: str, tipo: str = "texto") -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg-teste",
        remetente="destino-teste",
        tipo=tipo,
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _estado(fluxo: str = "captura") -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=fluxo,
        passo="inicio",
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _registro(
    fluxos: Sequence[FluxoFalso], regras: Sequence[tuple[str, str]] = ()
) -> RegistroFluxos:
    return RegistroFluxos(
        fluxos=list(fluxos),
        comandos=COMANDOS_PADRAO,
        regras=[(compile(padrao), nome) for padrao, nome in regras],
    )


def _todos_fluxos() -> dict[str, FluxoFalso]:
    return {
        n: FluxoFalso(n) for n in ("apagar", "pausar", "voltar", "ajuda", "captura", "lembrete")
    }


# ---------- etapa 2: comando ----------


@pytest.mark.parametrize(
    ("texto", "fluxo"),
    [
        ("APAGAR", "apagar"),
        ("apagar", "apagar"),
        ("  Apagar  ", "apagar"),
        ("PAUSAR", "pausar"),
        ("parar", "pausar"),
        ("PARAR!", "pausar"),
        ("VOLTAR", "voltar"),
        ("Voltar.", "voltar"),
        ("AJUDA", "ajuda"),
        ("ajuda?", "ajuda"),
    ],
)
async def test_comando_com_mensagem_inteira_inicia_o_fluxo(texto: str, fluxo: str) -> None:
    fluxos = _todos_fluxos()
    etapa = EtapaComando(_registro(list(fluxos.values())))

    decisao = await etapa.aplicar(_mensagem(texto), None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "comando"
    assert decisao.acoes == [EnviarTexto(ChaveTexto(f"teste.{fluxo}.iniciou"))]
    assert len(fluxos[fluxo].chamadas_iniciar) == 1


async def test_comando_normaliza_acento_caixa_e_espacos() -> None:
    registro = RegistroFluxos(fluxos=[FluxoFalso("ajuda")], comandos={"ajuda": "ajuda"}, regras=[])
    etapa = EtapaComando(registro)

    decisao = await etapa.aplicar(_mensagem("  AJÚDA \n"), None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "comando"


@pytest.mark.parametrize(
    "texto",
    [
        "vou apagar a luz",
        "quero apagar meus dados",
        "apagar tudo",
        "pausar lembretes",
        "me ajuda",
        "",
        "   ",
        "oi",
    ],
)
async def test_frase_que_contem_comando_nao_e_comando(texto: str) -> None:
    fluxos = _todos_fluxos()
    etapa = EtapaComando(_registro(list(fluxos.values())))

    assert await etapa.aplicar(_mensagem(texto), None, _contexto()) is None
    assert all(f.chamadas_iniciar == [] for f in fluxos.values())


async def test_comando_ignora_entrada_que_nao_e_mensagem() -> None:
    etapa = EtapaComando(_registro(list(_todos_fluxos().values())))

    resposta = RespostaOpcao(opcao_id="abc", texto="apagar")

    assert await etapa.aplicar(resposta, None, _contexto()) is None


async def test_comando_ganha_de_fluxo_ativo() -> None:
    fluxos = _todos_fluxos()
    registro = _registro(list(fluxos.values()))
    roteador = Roteador(
        registro,
        ConfigVazia(),
        etapas=[EtapaComando(registro), EtapaFluxoAtivo(registro)],
    )

    acoes = await roteador.handle(_mensagem("PAUSAR"), _estado("captura"), _contexto())

    assert acoes[:-1] == [EnviarTexto(ChaveTexto("teste.pausar.iniciou"))]
    assert acoes[-1] == RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": "comando"})
    assert fluxos["captura"].chamadas_tratar == []


async def test_texto_nao_comando_segue_para_o_fluxo_ativo() -> None:
    fluxos = _todos_fluxos()
    registro = _registro(list(fluxos.values()))
    roteador = Roteador(
        registro,
        ConfigVazia(),
        etapas=[EtapaComando(registro), EtapaFluxoAtivo(registro)],
    )

    acoes = await roteador.handle(_mensagem("vou apagar a luz"), _estado("captura"), _contexto())

    assert acoes[-1] == RegistrarEvento(TipoEvento("rota.decidida"), {"etapa": "fluxo_ativo"})
    assert len(fluxos["captura"].chamadas_tratar) == 1


async def test_comando_com_fluxo_nao_registrado_responde_em_breve() -> None:
    etapa = EtapaComando(_registro([]))

    decisao = await etapa.aplicar(_mensagem("apagar"), None, _contexto())

    assert decisao == Decisao(etapa="comando", acoes=[EnviarTexto(ChaveTexto("geral.em_breve"))])


@pytest.mark.parametrize("modo", ["erro", "excecao"])
async def test_falha_do_fluxo_do_comando_vira_erro_generico(modo: str) -> None:
    fluxo = FluxoFalso("apagar", erro=modo == "erro", excecao=modo == "excecao")
    etapa = EtapaComando(_registro([fluxo]))

    decisao = await etapa.aplicar(_mensagem("apagar"), None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "comando"
    assert decisao.acoes[0] == EnviarTexto(ChaveTexto("geral.erro_generico"))


def test_tabela_padrao_tem_os_quatro_comandos_e_sinonimo() -> None:
    assert COMANDOS_PADRAO["apagar"] == "apagar"
    assert COMANDOS_PADRAO["pausar"] == "pausar"
    assert COMANDOS_PADRAO["parar"] == "pausar"
    assert COMANDOS_PADRAO["voltar"] == "voltar"
    assert COMANDOS_PADRAO["ajuda"] == "ajuda"
    assert COMANDOS_PADRAO["peso"] == "peso"


# ---------- etapa 4: regra ----------


async def test_regra_casa_e_inicia_o_fluxo() -> None:
    lembrete = FluxoFalso("lembrete")
    etapa = EtapaRegra(_registro([lembrete], [(r"^me lembra", "lembrete")]))

    decisao = await etapa.aplicar(_mensagem("Me lembra de beber água"), None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "regra"
    assert decisao.acoes == [EnviarTexto(ChaveTexto("teste.lembrete.iniciou"))]
    assert len(lembrete.chamadas_iniciar) == 1


async def test_regra_primeira_vence_em_ordem() -> None:
    a, b = FluxoFalso("lembrete"), FluxoFalso("captura")
    etapa = EtapaRegra(_registro([a, b], [(r"lembra", "lembrete"), (r"lembra", "captura")]))

    await etapa.aplicar(_mensagem("me lembra de algo"), None, _contexto())

    assert len(a.chamadas_iniciar) == 1
    assert b.chamadas_iniciar == []


async def test_regra_pula_as_que_nao_casam() -> None:
    a, b = FluxoFalso("lembrete"), FluxoFalso("captura")
    etapa = EtapaRegra(_registro([a, b], [(r"^xyz$", "lembrete"), (r"anota", "captura")]))

    decisao = await etapa.aplicar(_mensagem("anota isso"), None, _contexto())

    assert decisao is not None
    assert a.chamadas_iniciar == []
    assert len(b.chamadas_iniciar) == 1


async def test_regra_sem_correspondencia_devolve_none() -> None:
    etapa = EtapaRegra(_registro([FluxoFalso("lembrete")], [(r"^xyz$", "lembrete")]))

    assert await etapa.aplicar(_mensagem("oi"), None, _contexto()) is None


async def test_regra_sem_regras_devolve_none() -> None:
    assert await EtapaRegra(_registro([])).aplicar(_mensagem("oi"), None, _contexto()) is None


async def test_regra_ignora_entrada_que_nao_e_mensagem() -> None:
    etapa = EtapaRegra(_registro([FluxoFalso("lembrete")], [(r".*", "lembrete")]))

    assert await etapa.aplicar(RespostaOpcao(opcao_id="a", texto="oi"), None, _contexto()) is None


async def test_regra_com_fluxo_nao_registrado_responde_em_breve() -> None:
    etapa = EtapaRegra(_registro([], [(r"lembra", "lembrete")]))

    decisao = await etapa.aplicar(_mensagem("me lembra"), None, _contexto())

    assert decisao == Decisao(etapa="regra", acoes=[EnviarTexto(ChaveTexto("geral.em_breve"))])


async def test_falha_do_fluxo_da_regra_vira_erro_generico() -> None:
    etapa = EtapaRegra(_registro([FluxoFalso("lembrete", excecao=True)], [(r"lembra", "lembrete")]))

    decisao = await etapa.aplicar(_mensagem("me lembra"), None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "regra"
    assert decisao.acoes[0] == EnviarTexto(ChaveTexto("geral.erro_generico"))
