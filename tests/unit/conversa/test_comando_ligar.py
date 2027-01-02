"""LIGAR no motor de produção: roteamento, flag, cadastro, captura e a confirmação com "1"."""

from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest
from tests.fakes.captura import FakeExtrator, FakeRepositorioTarefas
from tests.fakes.estado_conversa import FakeRepositorioEstado
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio
from tests.fakes.ia import FakeIA
from tests.fakes.identidade import FakeIdentidade
from tests.fakes.perguntas import FakePerguntas
from tests.fakes.portas_worker import AGORA, portas_fake
from tests.fakes.whatsapp_link import FakeAccountMerge, FakeWhatsappLinkRepository

from tehia.apps.worker.composicao import montar_processador
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.contas.casos_de_uso.whatsapp_link import WhatsappLinking
from tehia.modulos.contas.dominio.whatsapp_link import AccountFacts, LinkState
from tehia.modulos.conversa.app.processar_entrada import Origem
from tehia.shared.conversa.contexto import StatusUsuario, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.crise import SinalCrise
from tehia.shared.resultado import Ok

PHONE = "5511988887777@s.whatsapp.net"
SECRET = "s" * 32  # noqa: S105
QUESTION = "quem a usa verá suas tarefas"
LINKED = "Agora confirme na tela de Conta"
PORTAL = "https://tehia.example"
OFFER = f"Peça o código em {PORTAL}/conta"


class _Crisis:
    def detectar(self, texto: str) -> SinalCrise:
        return SinalCrise(termo_id="t", versao_lista="v")


class Chat:
    def __init__(self, *, flag: bool = True, status: StatusUsuario = "ativo") -> None:
        portas, self.canal, _, self.events = portas_fake()
        self.me = UsuarioId(uuid4())
        self.web = UsuarioId(uuid4())
        self.links = FakeWhatsappLinkRepository(
            accounts={
                self.me: AccountFacts(status == "ativo", "7777", has_web_access=False),
                self.web: AccountFacts(True, None, has_web_access=True),
            }
        )
        self.linking = WhatsappLinking(self.links, FakeAccountMerge(), SECRET)
        identity = FakeIdentidade()
        user = UsuarioContexto(id=self.me, status=status, fuso="America/Sao_Paulo", destino=PHONE)
        identity._por_chave[("evolution", PHONE)] = user  # noqa: SLF001
        identity._por_id[self.me] = user  # noqa: SLF001
        self.states = FakeRepositorioEstado()
        self.tasks = FakeRepositorioTarefas()
        self.questions = FakePerguntas()
        self.extractor = FakeExtrator(Ok([TarefaExtraida("comprar pão")]))
        self.ai = FakeIA(resposta="ligar_whatsapp")
        values = {"roteamento_ia_ativo": "true", "numero_operador": "+5511999999999"}
        if flag:
            values["ligar_whatsapp_ativo"] = "true"
            values["web_url_base"] = PORTAL
        self.portas = replace(
            portas,
            identidade=identity,
            repositorio_estado=self.states,
            perguntas=self.questions,
            extrator=self.extractor,
            tarefas=self.tasks,
            lembretes=self.tasks,
            ia=self.ai,
            config=FakeConfiguracao(valores=values),
            linking=self.linking if flag else None,
        )
        self.processor = montar_processador(self.portas)
        self._count = 0

    def at(self, later: timedelta) -> None:
        self.portas = replace(self.portas, relogio=FakeRelogio(AGORA + later))
        self.processor = montar_processador(self.portas)

    async def code(self) -> str:
        issued = await self.linking.issue(self.web, AGORA)
        assert issued.code is not None
        return issued.code

    async def send(
        self, text: str, message_id: str | None = None, *, forwarded: bool = False
    ) -> str:
        """Manda a mensagem e devolve só o que saiu por causa dela."""
        before_texts = len(self.canal.mensagens_enviadas)
        before_questions = len(self.canal.perguntas_feitas)
        self._count += 1
        result = await self.processor.executar(
            MensagemRecebida(
                canal="evolution",
                id_externo=message_id or f"m{self._count}",
                remetente=PHONE,
                tipo="texto",
                texto=text,
                encaminhada=forwarded,
                recebida_em=AGORA.isoformat(),
            )
        )
        assert isinstance(result, Ok)
        return "\n".join(
            [
                *(t for _, t in self.canal.mensagens_enviadas[before_texts:]),
                *(
                    f"{q[2]}\n" + "\n".join(q[3])
                    for q in self.canal.perguntas_feitas[before_questions:]
                ),
            ]
        )

    def state_of_link(self) -> LinkState | None:
        found = self.links.pending.get(self.web)
        return None if found is None else found[1].state

    def failures(self) -> int:
        return self.links.errors.get(self.me, (0, AGORA))[0]


@pytest.mark.parametrize("status", ["novo", "em_cadastro", "ativo", "pausado"])
async def test_codigo_e_um_confirmam_sem_tocar_no_estado(status: StatusUsuario) -> None:
    chat = Chat(status=status)
    code = await chat.code()
    reply = await chat.send(f"LIGAR {code}")
    assert QUESTION in reply
    assert chat.state_of_link() is LinkState.WAITING_PHONE
    assert LINKED in await chat.send("1")
    assert chat.state_of_link() is LinkState.WAITING_WEB
    assert await chat.states.obter(chat.me, AGORA) is None
    assert chat.ai.chamadas == []
    assert chat.extractor.chamadas == []
    assert code not in repr(chat.events.registrados) + repr(chat.states._estados) + reply


async def test_cadastro_em_andamento_continua_de_onde_estava() -> None:
    chat = Chat(status="novo")
    await chat.send("oi")
    before = await chat.states.obter(chat.me, AGORA)
    assert before is not None
    assert QUESTION in await chat.send(f"LIGAR {await chat.code()}")
    assert LINKED in await chat.send("1")
    assert await chat.states.obter(chat.me, AGORA) == before


@pytest.mark.parametrize("after", ["1", "2"])
async def test_captura_aguardando_confirmacao_sobrevive(after: str) -> None:
    chat = Chat()
    await chat.send("comprar pão amanhã")
    before = await chat.states.obter(chat.me, AGORA)
    assert before is not None
    chat.at(timedelta(seconds=5))
    await chat.send(f"LIGAR {await chat.code()}")
    await chat.send(after)
    assert await chat.states.obter(chat.me, AGORA) == before
    assert chat.tasks.tarefas == []
    # A pergunta da captura volta a ser a aberta: o "1" seguinte salva a tarefa.
    await chat.send("1")
    assert len(chat.tasks.tarefas) == 1


@pytest.mark.parametrize("word", ["sim", "ok", "👍", "Ligar", "ligar", "FIZ", "comprar leite"])
async def test_so_o_um_confirma(word: str) -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    assert LINKED not in await chat.send(word)
    assert chat.state_of_link() is LinkState.WAITING_PHONE


async def test_nao_digitado_recusa() -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    assert "nada foi ligado" in await chat.send("não")
    assert chat.state_of_link() is None


async def test_pergunta_vencida_nao_confirma() -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    chat.at(timedelta(minutes=10))
    assert LINKED not in await chat.send("1")
    assert chat.state_of_link() is LinkState.WAITING_PHONE


async def test_mesma_mensagem_duas_vezes_gasta_um_erro() -> None:
    chat = Chat()
    for _ in range(2):
        await chat.send("LIGAR ABCD2345", message_id="same")
    assert chat.failures() == 1


async def test_mesmo_codigo_certo_duas_vezes_nao_muda_o_resultado() -> None:
    chat = Chat()
    text = f"LIGAR {await chat.code()}"
    await chat.send(text, message_id="same")
    assert await chat.send(text, message_id="same") == ""
    assert chat.failures() == 0
    assert chat.state_of_link() is LinkState.WAITING_PHONE


async def test_crise_vem_antes_e_nao_gasta_o_codigo() -> None:
    chat = Chat()
    code = await chat.code()
    chat.processor = montar_processador(chat.portas, _Crisis())
    reply = await chat.send(f"LIGAR {code}")
    assert QUESTION not in reply
    assert chat.state_of_link() is LinkState.WAITING_CODE


@pytest.mark.parametrize(
    "text", ["ligar dentista", "ligar dentista.", "ligar para a Ana às 15h", "LIGAR 12345678"]
)
async def test_tarefa_continua_tarefa_e_a_ia_nao_recebe_o_fluxo(text: str) -> None:
    chat = Chat()
    reply = await chat.send(text)
    assert "comprar pão" in reply.lower()
    assert chat.extractor.chamadas == [(chat.me, text)]
    ((_, intentions),) = chat.ai.chamadas
    assert "captura" in intentions
    assert "ligar_whatsapp" not in intentions
    assert chat.failures() == 0


@pytest.mark.parametrize("status", ["novo", "ativo"])
async def test_desligado_e_igual_a_hoje(status: StatusUsuario) -> None:
    off = Chat(flag=False, status=status)
    # Mesmo com o fluxo montado, a chave desligada não reconhece o comando.
    built = Chat(flag=False, status=status)
    built.portas = replace(built.portas, linking=built.linking)
    built.processor = montar_processador(built.portas)
    for text in ("LIGAR ABCD2345", "1"):
        expected = await off.send(text)
        assert await built.send(text) == expected
        assert QUESTION not in expected
    assert built.failures() == 0


async def test_a_pergunta_vai_so_como_texto_numerado() -> None:
    chat = Chat()
    reply = await chat.send(f"LIGAR {await chat.code()}")
    assert reply.endswith("\n1. Ligar\n2. Não")
    assert chat.canal.perguntas_feitas == []


@pytest.mark.parametrize("voted", ["1", "Ligar"])
async def test_voto_de_enquete_antiga_nao_confirma(voted: str) -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    question = await chat.questions.aberta_mais_recente(chat.me, AGORA)
    assert question is not None
    # É assim que o worker entrega um voto: preso à pergunta aberta mais recente.
    result = await chat.processor.executar(
        RespostaOpcao(opcao_id=str(question.pergunta_id), texto=voted),
        origem=Origem(canal="evolution", remetente=PHONE),
    )
    assert isinstance(result, Ok)
    assert chat.state_of_link() is LinkState.WAITING_PHONE


async def test_um_encaminhado_nao_confirma() -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    await chat.send("1", forwarded=True)
    assert chat.state_of_link() is LinkState.WAITING_PHONE


async def test_ligar_encaminhado_e_recusado_sem_gastar_o_codigo() -> None:
    chat = Chat()
    text = f"LIGAR {await chat.code()}"
    reply = await chat.send(text, forwarded=True)
    assert reply == "Digite você mesmo o código que aparece na sua tela."
    assert chat.state_of_link() is LinkState.WAITING_CODE
    assert chat.failures() == 0
    assert chat.extractor.chamadas == []
    assert QUESTION in await chat.send(text)


@pytest.mark.parametrize("template", ["LIGAR {}.", "ligar {} ", "Ligar {}!?\n", "  ligar {} ."])
async def test_pontuacao_e_espaco_no_fim_ainda_sao_o_comando(template: str) -> None:
    chat = Chat()
    code = await chat.code()
    assert QUESTION in await chat.send(template.format(code.lower()))
    assert chat.ai.chamadas == []
    assert chat.extractor.chamadas == []


async def _pending(chat: Chat, later: timedelta) -> object:
    view = await chat.linking.status(chat.web, AGORA + later)
    assert not view.linked
    return view.pending


async def test_dois_nao_liga_e_a_web_volta_ao_inicio() -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    assert await _pending(chat, timedelta()) is not None
    await chat.send("2")
    assert await _pending(chat, timedelta()) is None


async def test_deixar_vencer_nao_liga_e_a_web_volta_ao_inicio() -> None:
    chat = Chat()
    await chat.send(f"LIGAR {await chat.code()}")
    chat.at(timedelta(minutes=10))
    await chat.send("1")
    assert await _pending(chat, timedelta(minutes=10)) is None


async def test_primeiro_contato_oferece_a_conta_da_web_uma_vez() -> None:
    chat = Chat(status="novo")
    assert OFFER in await chat.send("oi")
    assert OFFER not in await chat.send("talvez")


async def test_desligado_o_primeiro_contato_nao_fala_da_web() -> None:
    chat = Chat(flag=False, status="novo")
    chat.portas = replace(
        chat.portas,
        config=FakeConfiguracao(valores={"web_url_base": PORTAL}),
        linking=chat.linking,
    )
    chat.processor = montar_processador(chat.portas)
    assert "Já tem conta na web" not in await chat.send("oi")
