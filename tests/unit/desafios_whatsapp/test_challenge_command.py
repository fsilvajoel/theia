"""Comando DESAFIO no WhatsApp: motor de produção sobre portas em memória."""

from dataclasses import replace
from datetime import date, datetime, timedelta
from uuid import uuid4

import pytest
from tests.fakes.captura import FakeExtrator, FakeRepositorioTarefas
from tests.fakes.challenges import FakeActiveDays, FakeChallengeRepository
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.ia import FakeIA
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.portas_worker import AGORA, portas_fake

from tehia.apps.worker.composicao import montar_processador
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.desafios.casos_de_uso.participate import Participation
from tehia.modulos.desafios.dominio.challenge import Challenge, ChallengeId, Topic
from tehia.modulos.desafios.fluxos.challenge_flow import ChallengeAccess
from tehia.shared.conversa.contexto import StatusUsuario, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.resultado import Ok

PHONE = "5511988887777@s.whatsapp.net"
LINK = "https://tehia.example"
MARKER = "XPTO-SEGREDO"
TODAY = date(2026, 12, 12)
ZONE = "America/Sao_Paulo"


class Chat:
    def __init__(self, *, flag: bool = True, status: StatusUsuario = "ativo") -> None:
        portas, self.canal, _, self.events = portas_fake()
        self.repository = FakeChallengeRepository()
        self.active = FakeActiveDays()
        self.locked: list[UsuarioId] = []
        self.account_exists = True
        self.questions = FakePerguntas()
        self.tasks = FakeRepositorioTarefas()
        self.me = UsuarioId(uuid4())
        identity = FakeIdentidade()
        user = UsuarioContexto(id=self.me, status=status, fuso=ZONE, destino=PHONE)
        identity._por_chave[("evolution", PHONE)] = user  # noqa: SLF001
        identity._por_id[self.me] = user  # noqa: SLF001
        self.repository.add_person(self.me, "Bia")
        values = {"web_url_base": LINK}
        if flag:
            values["desafios_ativos"] = "true"
        self.config = FakeConfiguracao(valores=values)

        async def lock_account(user_id: UsuarioId) -> bool:
            self.locked.append(user_id)
            return self.account_exists

        self.portas = replace(
            portas,
            identidade=identity,
            perguntas=self.questions,
            config=self.config,
            tarefas=self.tasks,
            lembretes=self.tasks,
            challenges=ChallengeAccess(self.repository, self.active, lock_account),
        )
        self.processor = montar_processador(self.portas)
        self._count = 0

    async def send(self, text: str) -> list[str]:
        """Manda a mensagem e devolve só o que saiu por causa dela."""
        before_texts = len(self.canal.mensagens_enviadas)
        before_questions = len(self.canal.perguntas_feitas)
        self._count += 1
        await self.processor.executar(
            MensagemRecebida(
                canal="evolution",
                id_externo=f"m{self._count}",
                remetente=PHONE,
                tipo="texto",
                texto=text,
                encaminhada=False,
                recebida_em="2026-12-12T12:00:00Z",
            )
        )
        return [
            *(t for _, t in self.canal.mensagens_enviadas[before_texts:]),
            *(
                f"{q[2]}\n" + "\n".join(q[3])
                for q in self.canal.perguntas_feitas[before_questions:]
            ),
        ]

    def options(self) -> tuple[str, ...]:
        return self.canal.perguntas_feitas[-1][3]

    async def challenge(
        self,
        *,
        owner: str = "Ana",
        starts_on: date = TODAY,
        duration: int = 7,
        topic: Topic = Topic.READING,
        member: bool = True,
        others: tuple[str, ...] = (),
    ) -> ChallengeId:
        owner_id = UsuarioId(uuid4())
        self.repository.add_person(owner_id, owner)
        challenge = Challenge(
            id=ChallengeId(uuid4()),
            owner_id=owner_id,
            topic=topic,
            duration=duration,
            starts_on=starts_on,
            timezone=ZONE,
            capacity=10,
            invite_version=1,
            released=True,
            goal=None,
            next_id=None,
        )
        assert await self.repository.create(challenge, uuid4().hex, uuid4().hex, AGORA)
        joined = AGORA - timedelta(days=30)
        await self.repository.add_member(challenge.id, owner_id, joined)
        for nickname in others:
            other = UsuarioId(uuid4())
            self.repository.add_person(other, nickname)
            await self.repository.add_member(challenge.id, other, joined + timedelta(seconds=1))
        if member:
            await self.repository.add_member(challenge.id, self.me, joined + timedelta(minutes=1))
        return challenge.id

    def marked(self) -> list[ChallengeId]:
        return [m.challenge_id for m in self.repository.marks if m.user_id == self.me]


async def test_sem_desafio_explica_e_manda_o_link() -> None:
    chat = Chat()
    await chat.challenge(member=False)
    (reply,) = await chat.send("DESAFIO")
    assert LINK in reply
    assert len(reply.splitlines()) <= 2
    assert chat.canal.perguntas_feitas == []


async def test_desafio_que_ainda_nao_comecou_ou_ja_acabou_nao_conta() -> None:
    chat = Chat()
    await chat.challenge(starts_on=TODAY + timedelta(days=1))
    await chat.challenge(starts_on=TODAY - timedelta(days=7))
    (reply,) = await chat.send("desafios")
    assert LINK in reply


async def test_um_desafio_mostra_resumo_e_oferece_marcar_sem_citar_os_outros() -> None:
    chat = Chat()
    await chat.challenge(others=("Carla", "Duda"))
    (reply,) = await chat.send("Desafio!")
    assert "Leitura · Ana · 7 dias" in reply
    assert "Dia 1 de 7" in reply
    assert "Grupo: 0 de 17 dias" in reply
    assert "Você: 0 pontos" in reply
    assert "Carla" not in reply
    assert "Duda" not in reply
    assert chat.options() == ("Marcar hoje", "Agora não")
    assert reply.count("?") == 1
    assert chat.marked() == []
    assert chat.locked == [chat.me]


async def test_grupo_pequeno_nao_mostra_total() -> None:
    chat = Chat()
    await chat.challenge()
    (reply,) = await chat.send("desafio")
    assert "Grupo" not in reply


async def test_marcar_e_explicito_vale_hoje_e_nao_duplica() -> None:
    chat = Chat()
    challenge_id = await chat.challenge()
    await chat.send("desafio")
    (reply,) = await chat.send("1")
    assert reply.startswith("Marcado!")
    assert "Você: 1 ponto, 1º lugar" in reply
    assert [(m.challenge_id, m.day) for m in chat.repository.marks] == [(challenge_id, TODAY)]
    assert [str(e.tipo) for e in chat.events.registrados].count("desafio.marcado") == 1

    await chat.send("1")  # pergunta já respondida
    (again,) = await chat.send("desafio")
    assert "Hoje já está marcado." in again
    assert chat.marked() == [challenge_id]


async def test_toque_repetido_em_pergunta_velha_nao_duplica() -> None:
    chat = Chat()
    challenge_id = await chat.challenge()
    await chat.send("desafio")
    label = chat.options()[0]
    await Participation(chat.repository, "", chat.active).mark(
        chat.me, ZONE, challenge_id, TODAY, AGORA
    )
    (reply,) = await chat.send(label)
    assert "Hoje já está marcado." in reply
    assert chat.marked() == [challenge_id]
    assert "desafio.marcado" not in [e.tipo for e in chat.events.registrados]


async def test_agora_nao_nao_marca() -> None:
    chat = Chat()
    await chat.challenge()
    await chat.send("desafio")
    (reply,) = await chat.send("2")
    assert "não marquei" in reply
    assert chat.marked() == []


async def test_fiz_logo_depois_do_comando_nunca_marca() -> None:
    chat = Chat()
    await chat.challenge()
    await chat.tasks.criar(
        chat.me,
        [NovaTarefa(texto=MARKER, origem=Origem.TEXTO, peso=PesoTarefa.MEDIA, quando=None)],
        AGORA,
    )
    for word in ("FIZ", "fiz!", "Feito", "ok", "sim", "👍", "concluir"):
        await chat.send("desafio")
        await chat.send(word)
        assert chat.marked() == [], word


async def test_numero_depois_da_lista_do_fiz_escolhe_tarefa_e_nao_marca() -> None:
    chat = Chat()
    await chat.challenge()
    await chat.tasks.criar(
        chat.me,
        [NovaTarefa(texto=MARKER, origem=Origem.TEXTO, peso=PesoTarefa.MEDIA, quando=None)],
        AGORA,
    )
    await chat.send("desafio")
    await chat.send("fiz")
    await chat.send("1")
    assert chat.marked() == []


async def test_dois_desafios_pergunta_qual_e_depois_oferece_marcar() -> None:
    chat = Chat()
    later = await chat.challenge(owner="Ana", duration=21)
    sooner = await chat.challenge(owner="Leo")
    (question,) = await chat.send("desafio")
    assert chat.options() == ("Desafio 1", "Desafio 2")
    assert question.startswith(
        "Em qual desafio?\n1. Leitura · Leo · 7 dias\n2. Leitura · Ana · 21 dias"
    )
    (summary,) = await chat.send("2")
    assert "Leitura · Ana · 21 dias" in summary
    assert chat.marked() == []
    await chat.send("1")
    assert chat.marked() == [later]
    assert sooner not in chat.marked()


async def test_nomes_iguais_ficam_distintos() -> None:
    chat = Chat()
    first = await chat.challenge(starts_on=TODAY - timedelta(days=2))
    second = await chat.challenge(starts_on=TODAY - timedelta(days=1))
    third = await chat.challenge(starts_on=TODAY - timedelta(days=1))
    (question,) = await chat.send("desafio")
    assert "1. Leitura · Ana · 7 dias (até 16/12)" in question
    assert "2. Leitura · Ana · 7 dias (até 17/12)" in question
    await chat.send("1")
    await chat.send("1")
    assert chat.marked() == [first]
    assert second != third


async def test_quatro_desafios_aparecem_todos() -> None:
    chat = Chat()
    for owner in ("A", "B", "C", "D"):
        await chat.challenge(owner=owner)
    await chat.send("desafio")
    assert chat.options() == ("Desafio 1", "Desafio 2", "Desafio 3", "Desafio 4")


async def test_mais_de_quatro_mostra_os_tres_que_terminam_antes_e_a_web() -> None:
    chat = Chat()
    for owner, start in (("A", 0), ("B", -4), ("C", -1), ("D", -3), ("E", -2)):
        await chat.challenge(owner=owner, starts_on=TODAY + timedelta(days=start))
    (question,) = await chat.send("desafio")
    assert "1. Leitura · B · 7 dias\n2. Leitura · D · 7 dias\n3. Leitura · E · 7 dias\n" in question
    assert chat.options() == ("Desafio 1", "Desafio 2", "Desafio 3", "Ver na web")
    (reply,) = await chat.send("4")
    assert LINK in reply
    assert chat.marked() == []


async def test_opcao_de_desafio_que_acabou_nao_marca_outro() -> None:
    chat = Chat()
    gone = await chat.challenge(owner="Leo")
    await chat.challenge(owner="Ana")
    (question,) = await chat.send("desafio")
    number = "1" if "1. Leitura · Leo" in question else "2"
    await chat.repository.remove_member(gone, chat.me)
    (reply,) = await chat.send(number)
    assert "Mande DESAFIO" in reply
    assert chat.marked() == []


async def test_texto_livre_com_a_pergunta_aberta_segue_para_a_captura() -> None:
    chat = Chat()
    await chat.challenge()
    today = Chat()
    today.portas = replace(today.portas, challenges=None)
    today.processor = montar_processador(today.portas)
    for text in ("comprar pão amanhã", "👍"):
        await chat.send("desafio")
        chat.questions._perguntas.clear()  # noqa: SLF001  # pergunta vencida, estado ainda vivo
        assert await chat.send(text) == await today.send(text), text
    assert chat.marked() == []


async def test_resposta_depois_de_outro_fluxo_nao_marca() -> None:
    chat = Chat()
    await chat.challenge()
    await chat.send("desafio")
    label = chat.options()[0]
    await chat.portas.repositorio_estado.limpar(chat.me)
    (reply,) = await chat.send(label)
    assert "Mande DESAFIO" in reply
    assert chat.marked() == []


async def test_pergunta_vence_na_virada_do_dia() -> None:
    chat = Chat()
    await chat.challenge()
    late = datetime.fromisoformat("2026-12-12T23:50:00-03:00")
    chat.portas = replace(chat.portas, relogio=FakeRelogio(late))
    chat.processor = montar_processador(chat.portas)
    await chat.send("desafio")
    question = await chat.questions.aberta_mais_recente(chat.me, late)
    assert question is not None
    assert question.expira_em == datetime.fromisoformat("2026-12-13T00:00:00-03:00")


async def test_conta_apagada_nao_responde_nem_marca() -> None:
    chat = Chat()
    await chat.challenge()
    await chat.send("desafio")
    chat.account_exists = False
    assert await chat.send("1") == []
    assert chat.marked() == []


async def test_desligado_cai_no_comportamento_de_hoje() -> None:
    off = Chat(flag=False)
    await off.challenge()
    today = Chat(flag=False)
    today.portas = replace(today.portas, challenges=None)
    today.processor = montar_processador(today.portas)
    for word in ("DESAFIO", "desafios"):
        assert await off.send(word) == await today.send(word)
    assert off.locked == []


async def test_desligado_depois_da_pergunta_nao_marca() -> None:
    chat = Chat()
    await chat.challenge()
    await chat.send("desafio")
    del chat.config.valores["desafios_ativos"]
    await chat.send("1")
    assert chat.marked() == []


async def test_quem_esta_em_cadastro_segue_o_cadastro() -> None:
    chat = Chat(status="em_cadastro")
    await chat.challenge()
    replies = await chat.send("desafio")
    assert not any("Leitura" in r for r in replies)
    assert chat.locked == []


@pytest.mark.parametrize("flag", [True, False])
async def test_ia_nunca_escolhe_o_desafio(flag: bool) -> None:
    chat = Chat(flag=flag)
    await chat.challenge()
    extractor = FakeExtrator(Ok([TarefaExtraida(descricao="comprar pão", quando=None, peso=1)]))
    chat.config.valores["roteamento_ia_ativo"] = "true"
    chat.portas = replace(chat.portas, ia=FakeIA(resposta="desafio"), extrator=extractor)
    chat.processor = montar_processador(chat.portas)
    (reply,) = await chat.send("comprar pão amanhã")
    assert extractor.chamadas == [(chat.me, "comprar pão amanhã")]
    assert "Comprar pão" in reply
    assert "Leitura" not in reply
    assert chat.locked == []


@pytest.mark.parametrize("marked", [True, False])
async def test_desafio_sem_pergunta_nova_nao_apaga_o_estado_de_outro_fluxo(marked: bool) -> None:
    chat = Chat()
    if marked:
        challenge_id = await chat.challenge()
        await Participation(chat.repository, "", chat.active).mark(
            chat.me, ZONE, challenge_id, TODAY, AGORA
        )
    states = chat.portas.repositorio_estado
    await states.salvar(chat.me, "captura", "confirmacao", {"n": 1}, AGORA)
    await chat.send("desafio")
    state = await states.obter(chat.me, AGORA)
    assert state is not None
    assert (state.fluxo, state.passo) == ("captura", "confirmacao")


async def test_ajuda_lista_o_desafio_so_com_a_flag() -> None:
    (on,) = await Chat().send("ajuda")
    (off,) = await Chat(flag=False).send("ajuda")
    original = Textos.carregar().textos["comandos.ajuda.lista"]
    assert off == original
    extra = [line for line in on.splitlines() if line.startswith("DESAFIO:")]
    assert len(extra) == 1
    assert [line for line in on.splitlines() if line not in extra] == original.splitlines()


async def test_com_salas_cada_resumo_termina_com_o_link_da_sessao() -> None:
    off, on = Chat(), Chat()
    on.config.valores["salas_ativas"] = "true"
    ids = [await chat.challenge() for chat in (off, on)]
    line = f"Bora junto por 25 minutos: {LINK}/desafios/{ids[1]}/sala"
    # Oferta, "Marcado!" e "já está marcado".
    for word in ("desafio", "1", "desafio"):
        (plain,) = await off.send(word)
        (linked,) = await on.send(word)
        assert "Bora junto" not in plain
        assert linked.count(line) == 1
        assert linked.replace(f"\n{line}", "") == plain
        if word == "desafio":
            text = on.canal.perguntas_feitas[-1][2] if "Quer marcar" in linked else linked
            assert text.endswith(line)
        states = [await chat.portas.repositorio_estado.obter(chat.me, AGORA) for chat in (off, on)]
        assert len({None if x is None else (x.fluxo, x.passo) for x in states}) == 1
    assert len(on.canal.perguntas_feitas) == len(off.canal.perguntas_feitas)


@pytest.mark.parametrize(
    ("starts_on", "released"),
    [
        (TODAY + timedelta(days=1), True),
        (TODAY - timedelta(days=7), True),
        (TODAY, False),
    ],
)
async def test_sem_desafio_em_andamento_nao_ha_link_de_sessao(
    starts_on: date, released: bool
) -> None:
    chat = Chat()
    chat.config.valores["salas_ativas"] = "true"
    challenge_id = await chat.challenge(starts_on=starts_on)
    stored = chat.repository.stored[challenge_id]
    stored.challenge = replace(stored.challenge, released=released)
    (reply,) = await chat.send("desafio")
    assert "Bora junto" not in reply
    assert "/sala" not in reply


async def test_nenhuma_resposta_cita_tarefa_privada() -> None:
    chat = Chat()
    seen: list[str] = []
    await chat.tasks.criar(
        chat.me,
        [NovaTarefa(texto=MARKER, origem=Origem.TEXTO, peso=PesoTarefa.MEDIA, quando=AGORA)],
        AGORA,
    )
    seen += await chat.send("desafio")  # sem desafio
    for owner in ("A", "B", "C", "D", "E"):
        await chat.challenge(owner=owner, others=("x", "y"))
    for word in ("desafio", "4", "desafio", "1", "2", "desafio", "1", "1", "desafio", "1"):
        seen += await chat.send(word)
    assert any("Hoje já está marcado." in t for t in seen)
    assert any("Marcado!" in t for t in seen)
    assert not any(MARKER in t for t in seen)
