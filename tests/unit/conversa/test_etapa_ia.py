"""Testes da etapa 5 do roteador: LLM como último recurso."""

from datetime import UTC, datetime
from uuid import uuid4

from tests.fakes.ia import FakeIA
from tehia.modulos.conversa.app.etapa_ia import EtapaIA
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, RegistrarEvento, TipoEvento
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
TEXTO_SECRETO = "texto-secreto-do-usuario"


class FluxoFalso:
    def __init__(self, nome: str) -> None:
        self._nome = nome
        self.chamadas: list[Entrada] = []

    @property
    def nome(self) -> str:
        return self._nome

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.chamadas.append(entrada)
        return Ok([EnviarTexto(ChaveTexto(f"teste.{self._nome}.iniciou"))])

    async def tratar(
        self, entrada: Entrada, estado: object, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok([])


class Config:
    def __init__(self, padrao: str | None = "captura") -> None:
        self._padrao = padrao

    def get(self, chave: str) -> str | None:
        return self._padrao if chave == "fluxo_padrao" else None


def _contexto(ativa: bool = True) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=UsuarioId(uuid4()), status="ativo", fuso="America/Sao_Paulo", destino="d"
        ),
        agora=AGORA,
        id_entrada="e",
        flags={"roteamento_ia_ativo": ativa},
    )


def _mensagem(texto: str = TEXTO_SECRETO) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m",
        remetente="d",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def _montar(ia: FakeIA, timeout: float = 1.0) -> tuple[EtapaIA, dict[str, FluxoFalso]]:
    fluxos = {n: FluxoFalso(n) for n in ("captura", "lembrete", "ajuda")}
    registro = RegistroFluxos(fluxos=list(fluxos.values()))
    return EtapaIA(registro, Config(), ia, timeout_s=timeout), fluxos


def _evento(acoes: list[Acao]) -> RegistrarEvento:
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert len(eventos) == 1
    assert eventos[0].tipo == TipoEvento("ia.roteamento")
    return eventos[0]


async def test_flag_desligada_nao_decide_nem_chama_a_ia() -> None:
    ia = FakeIA(resposta="lembrete")
    etapa, _ = _montar(ia)

    assert await etapa.aplicar(_mensagem(), None, _contexto(ativa=False)) is None
    assert ia.chamadas == []


async def test_flag_ausente_nao_decide() -> None:
    ia = FakeIA(resposta="lembrete")
    etapa, _ = _montar(ia)
    contexto = Contexto(
        usuario=_contexto().usuario, agora=AGORA, id_entrada="e", flags={}
    )

    assert await etapa.aplicar(_mensagem(), None, contexto) is None
    assert ia.chamadas == []


async def test_entrada_que_nao_e_mensagem_nao_decide() -> None:
    ia = FakeIA(resposta="lembrete")
    etapa, _ = _montar(ia)
    resposta = RespostaOpcao(
        canal="whatsapp", id_externo="m", remetente="d", pergunta_id="p", opcao="1"
    )

    assert await etapa.aplicar(resposta, None, _contexto()) is None
    assert ia.chamadas == []


async def test_resposta_valida_inicia_o_fluxo_escolhido() -> None:
    ia = FakeIA(resposta="lembrete")
    etapa, fluxos = _montar(ia)

    decisao = await etapa.aplicar(_mensagem(), None, _contexto())

    assert decisao is not None
    assert decisao.etapa == "ia"
    assert len(fluxos["lembrete"].chamadas) == 1
    assert fluxos["captura"].chamadas == []
    assert EnviarTexto(ChaveTexto("teste.lembrete.iniciou")) in decisao.acoes
    evento = _evento(decisao.acoes)
    assert evento.dados.get("fluxo") == "lembrete"


async def test_ia_recebe_o_texto_e_os_nomes_dos_fluxos_registrados() -> None:
    ia = FakeIA(resposta="ajuda")
    etapa, _ = _montar(ia)

    await etapa.aplicar(_mensagem(), None, _contexto())

    assert len(ia.chamadas) == 1
    texto, intencoes = ia.chamadas[0]
    assert texto == TEXTO_SECRETO
    assert set(intencoes) == {"captura", "lembrete", "ajuda"}


async def test_resposta_fora_da_lista_cai_no_fluxo_padrao() -> None:
    etapa, fluxos = _montar(FakeIA(resposta="inventado"))

    decisao = await etapa.aplicar(_mensagem(), None, _contexto())

    assert decisao is not None
    assert len(fluxos["captura"].chamadas) == 1
    assert fluxos["lembrete"].chamadas == []
    assert _evento(decisao.acoes).dados.get("fluxo") == "captura"


async def test_erro_da_ia_cai_no_fluxo_padrao() -> None:
    etapa, fluxos = _montar(FakeIA(erro=True))

    decisao = await etapa.aplicar(_mensagem(), None, _contexto())

    assert decisao is not None
    assert len(fluxos["captura"].chamadas) == 1
    assert _evento(decisao.acoes).dados.get("fluxo") == "captura"


async def test_excecao_da_ia_cai_no_fluxo_padrao() -> None:
    etapa, fluxos = _montar(FakeIA(excecao=True))

    decisao = await etapa.aplicar(_mensagem(), None, _contexto())

    assert decisao is not None
    assert len(fluxos["captura"].chamadas) == 1


async def test_timeout_cai_no_fluxo_padrao() -> None:
    etapa, fluxos = _montar(FakeIA(resposta="lembrete", atraso=0.3), timeout=0.05)

    decisao = await etapa.aplicar(_mensagem(), None, _contexto())

    assert decisao is not None
    assert len(fluxos["captura"].chamadas) == 1
    assert fluxos["lembrete"].chamadas == []


async def test_evento_nao_carrega_o_texto_do_usuario() -> None:
    for ia in (FakeIA(resposta="lembrete"), FakeIA(resposta="x"), FakeIA(erro=True)):
        etapa, _ = _montar(ia)
        decisao = await etapa.aplicar(_mensagem(), None, _contexto())
        assert decisao is not None
        assert TEXTO_SECRETO not in repr(_evento(decisao.acoes))
