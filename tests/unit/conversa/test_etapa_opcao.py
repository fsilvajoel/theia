"""Testes da etapa de resposta de opção (cenários da spec perguntas-com-opcoes)."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from tests.fakes.perguntas import FakePerguntas

from tehia.modulos.conversa.app.etapa_opcao import EtapaOpcao
from tehia.modulos.conversa.app.etapas import Decisao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    EsquecerUsuario,
    LimparEstado,
    Perguntar,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import ESPERA_NUMERO, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.perguntas import PerguntaAberta
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
OPCOES = ("Fiz", "Adiar 15 min", "Hoje não")
_TRATOU = EnviarTexto(ChaveTexto("teste.tratou"))
_INICIOU = EnviarTexto(ChaveTexto("teste.iniciou"))


class FluxoFalso:
    def __init__(self, nome: str = "lembrete", falha: str | None = None) -> None:
        self._nome = nome
        self._falha = falha
        self.iniciar_chamadas: list[Entrada] = []
        self.tratar_chamadas: list[tuple[Entrada, EstadoConversa]] = []

    @property
    def nome(self) -> str:
        return self._nome

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.iniciar_chamadas.append(entrada)
        return self._resultado(_INICIOU)

    async def tratar(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        self.tratar_chamadas.append((entrada, estado))
        return self._resultado(_TRATOU)

    def _resultado(self, acao: Acao) -> Resultado[list[Acao], list[Erro]]:
        if self._falha == "excecao":
            raise RuntimeError("falha de teste")
        if self._falha == "err":
            return Err([Erro(codigo="teste.erro", mensagem="erro")])
        return Ok([acao])


def _contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="dest"
        ),
        agora=AGORA,
        id_entrada="entrada-teste",
        flags={},
    )


def _estado(fluxo: str = "lembrete", passo: str = "aguardando") -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo=fluxo,
        passo=passo,
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _texto(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg",
        remetente="dest",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


async def _pergunta(
    perguntas: FakePerguntas,
    opcoes: Sequence[str] = OPCOES,
    validade: timedelta = timedelta(hours=1),
    fluxo: str = "lembrete",
) -> PerguntaId:
    pergunta_id = PerguntaId(uuid4())
    await perguntas.registrar(
        USUARIO_ID,
        Perguntar(
            pergunta_id=pergunta_id,
            fluxo=fluxo,
            chave=ChaveTexto("teste.pergunta"),
            opcoes=tuple(ChaveTexto(o) for o in opcoes),
            expira_em=AGORA + validade,
        ),
        tuple(opcoes),
        AGORA - timedelta(minutes=5),
    )
    return pergunta_id


def _voto(pergunta_id: UUID, texto: str) -> RespostaOpcao:
    return RespostaOpcao(opcao_id=str(pergunta_id), texto=texto)


def _etapa(perguntas: FakePerguntas, fluxo: FluxoFalso | None) -> EtapaOpcao:
    registro = RegistroFluxos(fluxos=[fluxo] if fluxo is not None else [])
    return EtapaOpcao(registro, perguntas)


def _opcao_resposta(fluxo: FluxoFalso) -> RespostaOpcao:
    entrada = fluxo.tratar_chamadas[0][0] if fluxo.tratar_chamadas else fluxo.iniciar_chamadas[0]
    assert isinstance(entrada, RespostaOpcao)
    return entrada


@pytest.mark.parametrize(
    ("texto", "indice"),
    [
        ("1", 0),
        ("2", 1),
        (" 3 ", 2),
        ("fiz", 0),
        ("adiar 15 min", 1),
    ],
)
async def test_texto_digitado_registra_opcao_da_pergunta_aberta(texto: str, indice: int) -> None:
    perguntas = FakePerguntas()
    pergunta_id = await _pergunta(perguntas)
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(_texto(texto), _estado(), _contexto())

    assert decisao == Decisao(etapa="opcao", acoes=[_TRATOU])
    assert perguntas.respostas == {pergunta_id: indice}
    resposta = _opcao_resposta(fluxo)
    assert resposta.opcao_id == str(indice + 1)
    assert resposta.texto == OPCOES[indice]


@pytest.mark.parametrize(
    ("texto", "indice"),
    [("Fiz", 0), ("2", 1), ("hoje nao", 2)],
)
async def test_voto_na_enquete_registra_pela_pergunta_do_voto(texto: str, indice: int) -> None:
    perguntas = FakePerguntas()
    outra = await _pergunta(perguntas)
    alvo = await _pergunta(perguntas)
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(_voto(alvo, texto), _estado(), _contexto())

    assert decisao == Decisao(etapa="opcao", acoes=[_TRATOU])
    assert perguntas.respostas == {alvo: indice}
    assert outra not in perguntas.respostas


async def test_voto_trocado_vale_o_primeiro_e_ignora_a_troca() -> None:
    perguntas = FakePerguntas()
    pergunta_id = await _pergunta(perguntas)
    fluxo = FluxoFalso()
    etapa = _etapa(perguntas, fluxo)

    primeiro = await etapa.aplicar(_voto(pergunta_id, "Fiz"), _estado(), _contexto())
    segundo = await etapa.aplicar(_voto(pergunta_id, "Hoje não"), _estado(), _contexto())
    repetido = await etapa.aplicar(_voto(pergunta_id, "Fiz"), _estado(), _contexto())

    assert primeiro == Decisao(etapa="opcao", acoes=[_TRATOU])
    assert segundo is not None
    assert segundo.etapa == "opcao"
    assert segundo.acoes == [
        RegistrarEvento(TipoEvento("opcao.ignorada"), {"motivo": "ja_respondida"})
    ]
    assert repetido is not None
    assert [a.tipo for a in repetido.acoes if isinstance(a, RegistrarEvento)] == [
        TipoEvento("opcao.ignorada")
    ]
    assert perguntas.respostas == {pergunta_id: 0}
    assert len(fluxo.tratar_chamadas) == 1


async def test_numero_digitado_apos_resposta_nao_reabre_a_pergunta() -> None:
    perguntas = FakePerguntas()
    pergunta_id = await _pergunta(perguntas)
    fluxo = FluxoFalso()
    etapa = _etapa(perguntas, fluxo)

    await etapa.aplicar(_texto("1"), _estado(), _contexto())
    depois = await etapa.aplicar(_texto("2"), _estado(), _contexto())

    # pergunta ja respondida nao e mais "aberta": segue a cascata
    assert depois is None
    assert perguntas.respostas == {pergunta_id: 0}


@pytest.mark.parametrize(
    "texto",
    ["depois vejo isso", "", "4", "0", "12", "fiz isso", "talvez", "1 2"],
)
async def test_texto_livre_segue_a_cascata_e_pergunta_continua_aberta(texto: str) -> None:
    perguntas = FakePerguntas()
    pergunta_id = await _pergunta(perguntas)
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(_texto(texto), _estado(), _contexto())

    assert decisao is None
    assert perguntas.respostas == {}
    assert fluxo.tratar_chamadas == []
    assert fluxo.iniciar_chamadas == []
    aberta = await perguntas.aberta_mais_recente(USUARIO_ID, AGORA)
    assert aberta is not None
    assert aberta.pergunta_id == pergunta_id


async def test_sem_pergunta_aberta_segue_a_cascata() -> None:
    perguntas = FakePerguntas()

    decisao = await _etapa(perguntas, FluxoFalso()).aplicar(_texto("1"), None, _contexto())

    assert decisao is None


async def test_pergunta_expirada_nao_conta_como_aberta() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas, validade=timedelta(seconds=-1))

    decisao = await _etapa(perguntas, FluxoFalso()).aplicar(_texto("1"), None, _contexto())

    assert decisao is None
    assert perguntas.respostas == {}


async def test_voto_em_pergunta_expirada_e_ignorado() -> None:
    perguntas = FakePerguntas()
    pergunta_id = await _pergunta(perguntas, validade=timedelta(seconds=-1))
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(_voto(pergunta_id, "Fiz"), None, _contexto())

    assert decisao is not None
    assert decisao.acoes == [RegistrarEvento(TipoEvento("opcao.ignorada"), {"motivo": "expirada"})]
    assert perguntas.respostas == {}
    assert fluxo.tratar_chamadas == []


@pytest.mark.parametrize("opcao_id", ["nao-e-uuid", "00000000-0000-4000-8000-000000000000", ""])
async def test_voto_de_pergunta_desconhecida_e_ignorado(opcao_id: str) -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(
        RespostaOpcao(opcao_id=opcao_id, texto="Fiz"), None, _contexto()
    )

    assert decisao is not None
    assert decisao.etapa == "opcao"
    assert decisao.acoes == [
        RegistrarEvento(TipoEvento("opcao.ignorada"), {"motivo": "desconhecida"})
    ]
    assert perguntas.respostas == {}
    assert fluxo.tratar_chamadas == []


async def test_voto_de_outro_usuario_e_ignorado() -> None:
    perguntas = FakePerguntas()
    pergunta_id = PerguntaId(uuid4())
    await perguntas.registrar(
        UsuarioId(uuid4()),
        Perguntar(
            pergunta_id=pergunta_id,
            fluxo="lembrete",
            chave=ChaveTexto("teste.pergunta"),
            opcoes=(ChaveTexto("Sim"), ChaveTexto("Não")),
            expira_em=AGORA + timedelta(hours=1),
        ),
        ("Sim", "Não"),
        AGORA,
    )

    decisao = await _etapa(perguntas, FluxoFalso()).aplicar(
        _voto(pergunta_id, "Sim"), None, _contexto()
    )

    assert decisao is not None
    assert decisao.acoes == [
        RegistrarEvento(TipoEvento("opcao.ignorada"), {"motivo": "desconhecida"})
    ]
    assert perguntas.respostas == {}


async def test_voto_que_nao_bate_com_nenhuma_opcao_e_ignorado_e_pergunta_segue_aberta() -> None:
    perguntas = FakePerguntas()
    pergunta_id = await _pergunta(perguntas)

    decisao = await _etapa(perguntas, FluxoFalso()).aplicar(
        _voto(pergunta_id, "Outra coisa"), None, _contexto()
    )

    assert decisao is not None
    assert decisao.acoes == [
        RegistrarEvento(TipoEvento("opcao.ignorada"), {"motivo": "opcao_invalida"})
    ]
    assert perguntas.respostas == {}
    assert await perguntas.aberta_mais_recente(USUARIO_ID, AGORA) is not None


async def test_sem_estado_do_fluxo_dono_inicia_o_fluxo() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(_texto("1"), None, _contexto())

    assert decisao == Decisao(etapa="opcao", acoes=[_INICIOU])
    assert fluxo.tratar_chamadas == []
    assert len(fluxo.iniciar_chamadas) == 1


async def test_estado_de_outro_fluxo_inicia_o_fluxo_dono_da_pergunta() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    fluxo = FluxoFalso()

    decisao = await _etapa(perguntas, fluxo).aplicar(
        _texto("1"), _estado(fluxo="captura"), _contexto()
    )

    assert decisao == Decisao(etapa="opcao", acoes=[_INICIOU])
    assert fluxo.tratar_chamadas == []


async def test_estado_do_fluxo_dono_chama_tratar_com_esse_estado() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    fluxo = FluxoFalso()
    estado = _estado()

    await _etapa(perguntas, fluxo).aplicar(_texto("1"), estado, _contexto())

    assert [e for _, e in fluxo.tratar_chamadas] == [estado]
    assert fluxo.iniciar_chamadas == []


@pytest.mark.parametrize("falha", ["excecao", "err"])
async def test_falha_do_fluxo_vira_erro_generico(falha: str) -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)

    decisao = await _etapa(perguntas, FluxoFalso(falha=falha)).aplicar(
        _texto("1"), _estado(), _contexto()
    )

    assert decisao == Decisao(
        etapa="opcao",
        acoes=[
            EnviarTexto(ChaveTexto("geral.erro_generico")),
            LimparEstado(),
            RegistrarEvento(TipoEvento("fluxo.erro"), {"fluxo": "lembrete"}),
        ],
    )


async def test_fluxo_dono_nao_registrado_responde_em_breve_e_limpa_estado() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)

    decisao = await _etapa(perguntas, None).aplicar(_texto("1"), _estado(), _contexto())

    assert decisao == Decisao(
        etapa="opcao",
        acoes=[EnviarTexto(ChaveTexto("geral.em_breve")), LimparEstado()],
    )


async def test_evento_proativo_nao_e_resposta_de_opcao() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    proativo = EventoProativo(
        id_evento="ev-1",
        usuario_id=USUARIO_ID,
        fluxo="lembrete",
        tipo="lembrete.toque",
        dados={},
        disparado_em=AGORA,
    )

    decisao = await _etapa(perguntas, FluxoFalso()).aplicar(proativo, None, _contexto())

    assert decisao is None
    assert perguntas.respostas == {}


async def test_mensagem_de_audio_nao_responde_pergunta() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    audio = MensagemRecebida(
        canal="whatsapp",
        id_externo="a1",
        remetente="dest",
        tipo="audio",
        texto="1",
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )

    decisao = await _etapa(perguntas, FluxoFalso()).aplicar(audio, None, _contexto())

    assert decisao is None
    assert perguntas.respostas == {}


async def test_pergunta_mais_recente_e_a_escolhida_para_texto() -> None:
    perguntas = FakePerguntas()
    antiga = await _pergunta(perguntas)
    nova = PerguntaId(uuid4())
    await perguntas.registrar(
        USUARIO_ID,
        Perguntar(
            pergunta_id=nova,
            fluxo="lembrete",
            chave=ChaveTexto("teste.pergunta"),
            opcoes=(ChaveTexto("Sim"), ChaveTexto("Não")),
            expira_em=AGORA + timedelta(hours=1),
        ),
        ("Sim", "Não"),
        AGORA,
    )

    await _etapa(perguntas, FluxoFalso()).aplicar(_texto("2"), None, _contexto())

    assert perguntas.respostas == {nova: 1}
    assert antiga not in perguntas.respostas


async def test_passo_que_espera_numero_nao_responde_pergunta_aberta() -> None:
    perguntas = FakePerguntas()
    await _pergunta(perguntas)
    etapa = _etapa(perguntas, FluxoFalso())
    estado = replace(_estado("peso", "tarefa"), dados={ESPERA_NUMERO: True})

    assert await etapa.aplicar(_texto("1"), estado, _contexto()) is None
    assert perguntas.respostas == {}
    # Rótulo digitado continua respondendo à pergunta.
    assert await etapa.aplicar(_texto("Fiz"), estado, _contexto()) is not None


class _Lost(FakePerguntas):
    """A marcação perde a corrida: a pergunta sumiu (junção) ou outra mensagem a respondeu."""

    def __init__(self, vanished: bool) -> None:
        super().__init__()
        self.vanished = vanished

    async def marcar_respondida(
        self, pergunta_id: PerguntaId, indice: int, agora: datetime
    ) -> bool:
        return False

    async def por_id(self, pergunta_id: PerguntaId) -> PerguntaAberta | None:
        return None if self.vanished else await super().por_id(pergunta_id)


@pytest.mark.parametrize(
    ("flow", "typed", "vanished", "told"),
    [
        ("apagar", "1", True, True),
        ("apagar", "1", False, False),
        ("apagar", "2", True, False),
        ("lembrete", "1", True, False),
    ],
)
async def test_only_a_vanished_erase_question_is_answered(
    flow: str, typed: str, vanished: bool, told: bool
) -> None:
    perguntas = _Lost(vanished)
    await _pergunta(perguntas, ("Apagar tudo", "Cancelar"), fluxo=flow)
    fluxo = FluxoFalso(nome=flow)
    etapa = EtapaOpcao(RegistroFluxos([fluxo]), perguntas)

    decisao = await etapa.aplicar(_texto(typed), None, _contexto())

    assert decisao is not None
    warned = [EsquecerUsuario(), EnviarTexto(ChaveTexto("comandos.apagar.nao_concluido"))]
    assert (decisao.acoes == warned) is told
    assert any(isinstance(acao, EnviarTexto) for acao in decisao.acoes) is told
    assert fluxo.iniciar_chamadas == []


@pytest.mark.parametrize(
    ("texto", "estado", "encerrada", "responde"),
    [
        ("1", None, True, True),
        (" 3 ", None, True, True),
        ("1", None, False, False),
        ("4", None, True, False),
        ("1 kg de arroz", None, True, False),
        # Há outra conversa em andamento: o número é dela.
        ("1", _estado("concluir"), True, False),
    ],
)
async def test_numero_apos_lembrete_encerrado(
    texto: str, estado: EstadoConversa | None, encerrada: bool, responde: bool
) -> None:
    async def closed(user_id: UsuarioId, agora: datetime) -> bool:
        return encerrada

    etapa = EtapaOpcao(RegistroFluxos([]), FakePerguntas(), closed_reminder=closed)

    decisao = await etapa.aplicar(_texto(texto), estado, _contexto())

    if responde:
        assert decisao is not None
        assert decisao.acoes == [EnviarTexto(ChaveTexto("lembrete.nada_pendente"))]
    else:
        assert decisao is None


async def test_numero_encaminhado_apos_lembrete_encerrado_segue_o_caminho_normal() -> None:
    async def closed(user_id: UsuarioId, agora: datetime) -> bool:
        return True

    etapa = EtapaOpcao(RegistroFluxos([]), FakePerguntas(), closed_reminder=closed)

    assert await etapa.aplicar(replace(_texto("1"), encaminhada=True), None, _contexto()) is None
