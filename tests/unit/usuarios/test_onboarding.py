from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest
from tests.fakes.consent import FakeRecordConsent
from tests.fakes.turmas import reservar_vaga_livre

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.usuarios.fluxos.onboarding import FluxoOnboarding
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.turmas import SituacaoVaga
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
PADRAO = time(8, 0)


class ConcluirFake:
    def __init__(self, resultado: Resultado[None, list[Erro]] | None = None) -> None:
        self._resultado: Resultado[None, list[Erro]] = (
            resultado if resultado is not None else Ok(None)
        )
        self.chamadas: list[tuple[UsuarioId, str, time, datetime]] = []

    async def __call__(
        self, usuario_id: UsuarioId, nome: str, checkin: time, consentiu_em: datetime
    ) -> Resultado[None, list[Erro]]:
        self.chamadas.append((usuario_id, nome, checkin, consentiu_em))
        return self._resultado


def contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="novo", fuso="America/Sao_Paulo", destino="5511999999999"
        ),
        agora=AGORA,
        id_entrada="msg-1",
        flags={},
    )


def estado(passo: str, **dados: str | int | bool | None) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="onboarding",
        passo=passo,
        dados=dict(dados),
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def msg(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg-1",
        remetente="5511999999999",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-12T12:00:00Z",
    )


def acoes(r: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(r, Ok)
    return r.valor


def chaves(lista: list[Acao]) -> list[str]:
    return [a.chave for a in lista if isinstance(a, EnviarTexto)]


async def test_iniciar_avisa_prototipo_e_pergunta_consentimento() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.iniciar(msg("oi"), contexto()))
    assert chaves(lista) == ["onboarding.aviso_prototipo"]
    perguntas = [a for a in lista if isinstance(a, Perguntar)]
    assert len(perguntas) == 1
    assert perguntas[0].fluxo == "onboarding"
    assert perguntas[0].opcoes == (
        ChaveTexto("onboarding.opcao_aceito"),
        ChaveTexto("onboarding.opcao_nao_aceito"),
    )
    salvar = [a for a in lista if isinstance(a, SalvarEstado)]
    assert salvar[0].fluxo == "onboarding"
    assert salvar[0].passo == "consentimento"
    assert dict(salvar[0].dados) == {}


async def test_consentimento_aceito_por_numero_ou_opcao_pede_nome() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    for entrada in (msg("1"), RespostaOpcao(opcao_id="1", texto="Aceito")):
        lista = acoes(await fluxo.tratar(entrada, estado("consentimento"), contexto()))
        assert chaves(lista) == ["onboarding.pedir_nome"]
        salvar = [a for a in lista if isinstance(a, SalvarEstado)][0]
        assert salvar.passo == "nome"
        assert dict(salvar.dados) == {}


async def test_sem_consentimento_encerra_sem_gravar_nada() -> None:
    concluir = ConcluirFake()
    fluxo = FluxoOnboarding(concluir, reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("2"), estado("consentimento"), contexto()))
    assert chaves(lista) == ["onboarding.encerrado_sem_consentimento"]
    assert any(isinstance(a, LimparEstado) for a in lista)
    assert not any(isinstance(a, SalvarEstado | RegistrarEvento) for a in lista)
    assert concluir.chamadas == []


async def test_resposta_invalida_no_consentimento_repete_a_pergunta() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("talvez"), estado("consentimento"), contexto()))
    assert any(isinstance(a, Perguntar) for a in lista)
    assert not any(isinstance(a, LimparEstado) for a in lista)
    salvar = [a for a in lista if isinstance(a, SalvarEstado)][0]
    assert salvar.passo == "consentimento"


async def test_nome_guardado_no_estado_e_pede_horario() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("  Ana  "), estado("nome"), contexto()))
    assert chaves(lista) == ["onboarding.pedir_horario"]
    salvar = [a for a in lista if isinstance(a, SalvarEstado)][0]
    assert salvar.passo == "horario"
    assert dict(salvar.dados) == {"nome": "Ana", "tentativas": 0}


async def test_nome_vazio_pede_de_novo() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("   "), estado("nome"), contexto()))
    assert chaves(lista) == ["onboarding.pedir_nome"]
    assert [a for a in lista if isinstance(a, SalvarEstado)][0].passo == "nome"


async def test_nome_muito_longo_e_cortado_no_limite() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("a" * 500), estado("nome"), contexto()))
    salvar = [a for a in lista if isinstance(a, SalvarEstado)][0]
    nome = salvar.dados["nome"]
    assert isinstance(nome, str)
    assert 0 < len(nome) <= 60


async def test_horario_valido_conclui() -> None:
    concluir = ConcluirFake()
    fluxo = FluxoOnboarding(concluir, reservar_vaga_livre, FakeRecordConsent())
    for texto, esperado in (("07:30", time(7, 30)), ("9h", time(9, 0)), ("21", time(21, 0))):
        concluir.chamadas.clear()
        lista = acoes(
            await fluxo.tratar(msg(texto), estado("horario", nome="Ana", tentativas=0), contexto())
        )
        assert concluir.chamadas == [(USUARIO_ID, "Ana", esperado, AGORA)]
        assert chaves(lista) == ["onboarding.concluido"]
        assert any(isinstance(a, LimparEstado) for a in lista)
        eventos = [a for a in lista if isinstance(a, RegistrarEvento)]
        assert [e.tipo for e in eventos] == ["onboarding.concluido"]
        assert eventos[0].dados == {"checkin_padrao": False}


async def test_pular_usa_padrao_0800() -> None:
    concluir = ConcluirFake()
    fluxo = FluxoOnboarding(concluir, reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(
        await fluxo.tratar(msg("pular"), estado("horario", nome="Ana", tentativas=0), contexto())
    )
    assert concluir.chamadas == [(USUARIO_ID, "Ana", PADRAO, AGORA)]
    eventos = [a for a in lista if isinstance(a, RegistrarEvento)]
    assert eventos[0].dados == {"checkin_padrao": True}


async def test_horario_invalido_pergunta_uma_vez_e_depois_usa_padrao() -> None:
    concluir = ConcluirFake()
    fluxo = FluxoOnboarding(concluir, reservar_vaga_livre, FakeRecordConsent())
    primeira = acoes(
        await fluxo.tratar(msg("xyz"), estado("horario", nome="Ana", tentativas=0), contexto())
    )
    assert concluir.chamadas == []
    assert chaves(primeira) == ["onboarding.horario_invalido"]
    salvar = [a for a in primeira if isinstance(a, SalvarEstado)][0]
    assert salvar.passo == "horario"
    assert dict(salvar.dados) == {"nome": "Ana", "tentativas": 1}
    await fluxo.tratar(msg("25:99"), estado("horario", nome="Ana", tentativas=1), contexto())
    assert concluir.chamadas == [(USUARIO_ID, "Ana", PADRAO, AGORA)]


async def test_falha_do_caso_de_uso_propaga_erro_sem_evento() -> None:
    erro = Erro(codigo="usuario.falha", mensagem="falhou")
    fluxo = FluxoOnboarding(ConcluirFake(Err([erro])), reservar_vaga_livre, FakeRecordConsent())
    r = await fluxo.tratar(msg("08:00"), estado("horario", nome="Ana", tentativas=0), contexto())
    assert isinstance(r, Err)
    assert r.erro == [erro]


async def test_passo_desconhecido_recomeca() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("oi"), estado("zzz"), contexto()))
    assert chaves(lista) == ["geral.recomecar"]


@pytest.mark.parametrize(
    ("situacao", "chave"),
    [
        (SituacaoVaga.FILA_DE_ESPERA, "onboarding.turma_lotada"),
        (SituacaoVaga.AMANHA, "onboarding.comeca_amanha"),
    ],
)
async def test_sem_vaga_avisa_e_encerra_o_cadastro(situacao: SituacaoVaga, chave: str) -> None:
    async def reservar(usuario_id: UsuarioId) -> Resultado[SituacaoVaga, list[Erro]]:
        return Ok(situacao)

    fluxo = FluxoOnboarding(ConcluirFake(), reservar, FakeRecordConsent())
    lista = acoes(await fluxo.tratar(msg("1"), estado("consentimento"), contexto()))
    assert chaves(lista) == [chave]
    assert any(isinstance(a, LimparEstado) for a in lista)
    assert not any(isinstance(a, SalvarEstado) for a in lista)
    assert chave in Textos.carregar().chaves()


@pytest.mark.parametrize(
    ("text", "code"),
    [
        ("ENTRAR abc234", "ABC234"),
        ("entrar ABC234.", "ABC234"),
        ("oi", None),
        ("quero entrar ABC234", None),
    ],
)
async def test_invite_code_is_kept_until_consent(text: str, code: str | None) -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    contexto = Contexto(
        usuario=UsuarioContexto(USUARIO_ID, "novo", "America/Sao_Paulo", "5511999999999"),
        agora=AGORA,
        id_entrada="m1",
        flags={},
    )
    entrada = MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente="5511999999999",
        tipo="texto",
        texto=text,
        encaminhada=False,
        recebida_em="",
    )

    resultado = await fluxo.iniciar(entrada, contexto)

    assert isinstance(resultado, Ok)
    [salvar] = [acao for acao in resultado.valor if isinstance(acao, SalvarEstado)]
    assert salvar.dados == ({} if code is None else {"convite": code})


def test_pergunta_de_consentimento_declara_18_anos_e_termo() -> None:
    texto = Textos.carregar().textos["onboarding.pergunta_consentimento"]
    assert "18 anos" in texto
    assert "termo de uso" in texto
    assert "não substitui médico" in texto
    assert "serviço de IA externo" in texto


async def test_accepting_records_consent_before_reserving_the_spot() -> None:
    record = FakeRecordConsent()
    seen: list[int] = []

    async def reserve(usuario_id: UsuarioId) -> Resultado[SituacaoVaga, list[Erro]]:
        seen.append(len(record.calls))
        return Ok(SituacaoVaga.FILA_DE_ESPERA)

    fluxo = FluxoOnboarding(ConcluirFake(), reserve, record)
    acoes(await fluxo.tratar(msg("1"), estado("consentimento"), contexto()))
    assert record.calls == [(USUARIO_ID, AGORA)]
    assert seen == [1]


async def test_refusal_and_unknown_answer_record_no_consent() -> None:
    record = FakeRecordConsent()
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, record)
    for answer in ("2", "talvez"):
        acoes(await fluxo.tratar(msg(answer), estado("consentimento"), contexto()))
    assert record.calls == []


def _link_messages(actions: list[Acao]) -> list[tuple[int, str]]:
    """Posição e endereço de cada mensagem com o link do termo."""
    return [
        (index, action.variaveis["link"])
        for index, action in enumerate(actions)
        if isinstance(action, EnviarTexto) and action.chave == "onboarding.link_termo"
    ]


@pytest.mark.parametrize("answer", [None, "talvez"])
async def test_every_consent_request_sends_the_terms_link_before_the_question(
    answer: str | None,
) -> None:
    fluxo = FluxoOnboarding(
        ConcluirFake(),
        reservar_vaga_livre,
        FakeRecordConsent(),
        web_url_base="https://tehia.example",
    )
    if answer is None:
        lista = acoes(await fluxo.iniciar(msg("oi"), contexto()))
    else:
        lista = acoes(await fluxo.tratar(msg(answer), estado("consentimento"), contexto()))
    ((position, link),) = _link_messages(lista)
    assert link == "https://tehia.example/termo"
    question = next(i for i, a in enumerate(lista) if isinstance(a, Perguntar))
    assert position < question
    text = Textos.carregar().renderizar(ChaveTexto("onboarding.link_termo"), {"link": link})
    assert isinstance(text, Ok)
    assert link in text.valor


async def test_without_portal_address_no_terms_link_is_sent() -> None:
    fluxo = FluxoOnboarding(ConcluirFake(), reservar_vaga_livre, FakeRecordConsent())
    lista = acoes(await fluxo.iniciar(msg("oi"), contexto()))
    assert _link_messages(lista) == []


def test_refusal_reply_says_what_stays_and_how_to_erase_it() -> None:
    text = Textos.carregar().textos["onboarding.encerrado_sem_consentimento"]
    assert "Não guardei nada" not in text
    assert "número" in text
    assert "APAGAR" in text


async def test_new_account_hears_about_the_summary_once() -> None:
    asked: list[UsuarioId] = []

    async def ask(user_id: UsuarioId, now: datetime) -> list[Acao]:
        asked.append(user_id)
        return [EnviarTexto(ChaveTexto("resumo_dia.pergunta"), {"hora": "20:45"})]

    fluxo = FluxoOnboarding(
        ConcluirFake(), reservar_vaga_livre, FakeRecordConsent(), ask_summary=ask
    )

    lista = acoes(
        await fluxo.tratar(msg("9h"), estado("horario", nome="Ana", tentativas=0), contexto())
    )

    assert chaves(lista) == ["onboarding.concluido", "resumo_dia.pergunta"]
    assert asked == [USUARIO_ID]


@pytest.mark.parametrize(
    ("offer", "base", "key"),
    [
        (True, "https://tehia.example", "onboarding.aviso_com_conta_web"),
        (False, "https://tehia.example", "onboarding.aviso_prototipo"),
        (True, None, "onboarding.aviso_prototipo"),
    ],
)
async def test_first_message_offers_the_web_account_only_when_linking_works(
    offer: bool, base: str | None, key: str
) -> None:
    fluxo = FluxoOnboarding(
        ConcluirFake(),
        reservar_vaga_livre,
        FakeRecordConsent(),
        web_url_base=base,
        offer_account_link=offer,
    )

    keys = chaves(acoes(await fluxo.iniciar(msg("oi"), contexto())))
    again = chaves(acoes(await fluxo.tratar(msg("talvez"), estado("consentimento"), contexto())))

    assert keys[0] == key
    assert not any(k.startswith("onboarding.aviso") for k in again)


def test_web_account_notice_adds_one_line_with_the_command_format() -> None:
    texts = Textos.carregar()
    plain = texts.textos["onboarding.aviso_prototipo"]
    offer = texts.textos["onboarding.aviso_com_conta_web"]

    first, line = offer.split("\n")

    assert first == plain
    assert "{link}" in line
    assert "LIGAR CÓDIGO" in line
