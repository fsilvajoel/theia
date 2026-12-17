"""Comando PESO: lista as pendentes, escolhe pelo número e muda só o peso dela."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from tehia.modulos.comandos.fluxos.peso import FluxoPeso
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import Acao, EnviarTexto, LimparEstado, SalvarEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import ESPERA_NUMERO, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.tarefas import TarefaPendente
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
PESSOA = UsuarioId(uuid4())
OUTRA = UsuarioId(uuid4())


class Tarefas:
    def __init__(self) -> None:
        self.por_pessoa = {
            PESSOA: [TarefaPendente(uuid4(), f"tarefa {n}", 1) for n in range(1, 6)],
            OUTRA: [TarefaPendente(uuid4(), "alheia", 1)],
        }
        self.alteracoes: list[tuple[UsuarioId, UUID, PesoTarefa]] = []
        self.falhar = False

    async def listar(self, usuario_id: UsuarioId) -> list[TarefaPendente]:
        return self.por_pessoa.get(usuario_id, [])

    async def alterar(
        self, usuario_id: UsuarioId, tarefa_id: UUID, peso: PesoTarefa
    ) -> Resultado[None, Erro]:
        if self.falhar:
            return Err(Erro(codigo="x", mensagem="x"))
        self.alteracoes.append((usuario_id, tarefa_id, peso))
        return Ok(None)


def contexto(usuario: UsuarioId = PESSOA, agora: datetime = AGORA) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(id=usuario, status="ativo", fuso="UTC", destino="1"),
        agora=agora,
        id_entrada="m",
        flags={},
    )


def msg(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="m",
        remetente="1",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-20T12:00:00Z",
    )


class Conversa:
    """Guarda o estado salvo entre os passos e renderiza tudo com o catálogo real."""

    def __init__(self, tarefas: Tarefas, usuario: UsuarioId = PESSOA) -> None:
        self.fluxo = FluxoPeso(tarefas.listar, tarefas.alterar)
        self.usuario = usuario
        self.estado: EstadoConversa | None = None

    async def enviar(self, texto: str, agora: datetime = AGORA) -> list[str]:
        ctx = contexto(self.usuario, agora)
        if self.estado is None:
            resultado = await self.fluxo.iniciar(msg(texto), ctx)
        else:
            resultado = await self.fluxo.tratar(msg(texto), self.estado, ctx)
        assert isinstance(resultado, Ok)
        return [self._aplicar(acao) for acao in resultado.valor if _visivel(acao)]

    def _aplicar(self, acao: Acao) -> str:
        if isinstance(acao, SalvarEstado):
            self.estado = EstadoConversa(
                self.usuario, "peso", acao.passo, acao.dados, AGORA, AGORA + timedelta(hours=24)
            )
            return "estado"
        if isinstance(acao, LimparEstado):
            self.estado = None
            return "fim"
        assert isinstance(acao, EnviarTexto)
        renderizado = Textos.carregar().renderizar(acao.chave, acao.variaveis)
        assert isinstance(renderizado, Ok)
        return renderizado.valor


def _visivel(acao: Acao) -> bool:
    return isinstance(acao, EnviarTexto | SalvarEstado | LimparEstado)


async def test_lista_as_cinco_e_altera_so_a_quarta() -> None:
    tarefas = Tarefas()
    conversa = Conversa(tarefas)
    lista = (await conversa.enviar("peso"))[0]
    assert all(f"{n}. tarefa {n} (leve)" in lista for n in range(1, 6))
    assert conversa.estado is not None
    assert conversa.estado.dados[ESPERA_NUMERO] is True
    assert "tarefa 4" in (await conversa.enviar("4"))[0]
    assert "crítica" in (await conversa.enviar("5"))[0]
    quarta = tarefas.por_pessoa[PESSOA][3]
    assert tarefas.alteracoes == [(PESSOA, quarta.id, PesoTarefa.CRITICA)]
    assert conversa.estado is None


async def test_entrada_invalida_repete_a_pergunta_sem_alterar() -> None:
    tarefas = Tarefas()
    conversa = Conversa(tarefas)
    await conversa.enviar("peso")
    for texto in ("0", "6", "abc"):
        assert "Qual tarefa" in (await conversa.enviar(texto))[0]
    await conversa.enviar("2")
    for texto in ("2", "4", "10", "leve"):
        assert "Qual o novo peso" in (await conversa.enviar(texto))[0]
    assert tarefas.alteracoes == []


async def test_nao_alcanca_tarefa_de_outra_pessoa() -> None:
    tarefas = Tarefas()
    conversa = Conversa(tarefas, OUTRA)
    lista = (await conversa.enviar("peso"))[0]
    assert "alheia" in lista
    assert "tarefa 1" not in lista
    await conversa.enviar("1")
    await conversa.enviar("3")
    assert tarefas.alteracoes == [(OUTRA, tarefas.por_pessoa[OUTRA][0].id, PesoTarefa.MEDIA)]


async def test_sem_pendente_avisa() -> None:
    conversa = Conversa(Tarefas(), UsuarioId(uuid4()))
    assert "não tem tarefa pendente" in (await conversa.enviar("peso"))[0]
    assert conversa.estado is None


async def test_cancelar_prazo_vencido_e_tarefa_indisponivel_encerram() -> None:
    tarefas = Tarefas()
    conversa = Conversa(tarefas)
    await conversa.enviar("peso")
    assert "não mudei nada" in (await conversa.enviar("cancelar"))[0]
    await conversa.enviar("peso")
    assert "não mudei nada" in (await conversa.enviar("1", AGORA + timedelta(hours=2)))[0]
    tarefas.falhar = True
    for texto in ("peso", "1"):
        await conversa.enviar(texto)
    assert "Não consegui mudar" in (await conversa.enviar("5"))[0]
    assert conversa.estado is None
    assert tarefas.alteracoes == []
