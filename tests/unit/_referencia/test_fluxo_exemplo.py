from datetime import UTC, datetime, timedelta
from uuid import uuid4

from tehia.modulos._referencia.fluxo_exemplo.fluxo import FluxoNotaRapida
from tehia.shared.conversa.acoes import (
    ChaveTexto,
    EnviarTexto,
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

AGORA = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())


class CriarNotaFake:
    def __init__(
        self, resultado: Resultado[None, list[Erro]] | None = None
    ) -> None:
        self._resultado: Resultado[None, list[Erro]] = (
            resultado if resultado is not None else Ok(None)
        )
        self.chamadas: list[tuple[UsuarioId, str]] = []

    async def __call__(
        self, usuario_id: UsuarioId, texto: str
    ) -> Resultado[None, list[Erro]]:
        self.chamadas.append((usuario_id, texto))
        return self._resultado


def criar_contexto() -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino="5511999999999",
        ),
        agora=AGORA,
        id_entrada="msg-1",
        flags={},
    )


def criar_estado(passo: str) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="nota_rapida",
        passo=passo,
        dados={},
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def criar_mensagem(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="whatsapp",
        id_externo="msg-1",
        remetente="5511999999999",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em="2026-12-11T12:00:00Z",
    )


async def test_iniciar_pergunta_sim_ou_nao_e_salva_passo_escolha() -> None:
    fake = CriarNotaFake()
    fluxo = FluxoNotaRapida(fake)

    resultado = await fluxo.iniciar(criar_mensagem("oi"), criar_contexto())

    assert isinstance(resultado, Ok)
    pergunta = resultado.valor[0]
    assert isinstance(pergunta, Perguntar)
    assert pergunta.fluxo == "nota_rapida"
    assert pergunta.chave == ChaveTexto("referencia.pergunta_nota")
    assert pergunta.opcoes == (
        ChaveTexto("referencia.opcao_sim"),
        ChaveTexto("referencia.opcao_nao"),
    )
    assert resultado.valor[1] == SalvarEstado(
        fluxo="nota_rapida", passo="escolha", dados={}
    )
    assert fake.chamadas == []


async def test_fluxo_completo_pergunta_resposta_1_nota_e_confirmacao() -> None:
    fake = CriarNotaFake()
    fluxo = FluxoNotaRapida(fake)
    contexto = criar_contexto()

    escolha = await fluxo.tratar(
        RespostaOpcao(opcao_id="1", texto=""), criar_estado("escolha"), contexto
    )
    assert escolha == Ok(
        [
            EnviarTexto(ChaveTexto("referencia.pedir_nota")),
            SalvarEstado(fluxo="nota_rapida", passo="nota", dados={}),
        ]
    )

    confirmacao = await fluxo.tratar(
        criar_mensagem("comprar leite"), criar_estado("nota"), contexto
    )

    assert confirmacao == Ok(
        [
            EnviarTexto(ChaveTexto("referencia.nota_criada")),
            LimparEstado(),
        ]
    )
    assert fake.chamadas == [(USUARIO_ID, "comprar leite")]


async def test_resposta_1_pelo_texto_da_opcao_tambem_segue() -> None:
    fake = CriarNotaFake()
    fluxo = FluxoNotaRapida(fake)

    resultado = await fluxo.tratar(
        RespostaOpcao(opcao_id="outro", texto="1"),
        criar_estado("escolha"),
        criar_contexto(),
    )

    assert isinstance(resultado, Ok)
    assert resultado.valor[0] == EnviarTexto(ChaveTexto("referencia.pedir_nota"))
    assert fake.chamadas == []


async def test_resposta_2_cancela_sem_chamar_criar_nota() -> None:
    fake = CriarNotaFake()
    fluxo = FluxoNotaRapida(fake)

    resultado = await fluxo.tratar(
        RespostaOpcao(opcao_id="2", texto=""),
        criar_estado("escolha"),
        criar_contexto(),
    )

    assert resultado == Ok(
        [
            EnviarTexto(ChaveTexto("referencia.cancelado")),
            LimparEstado(),
        ]
    )
    assert fake.chamadas == []


async def test_outra_resposta_repete_a_pergunta() -> None:
    fake = CriarNotaFake()
    fluxo = FluxoNotaRapida(fake)

    resultado = await fluxo.tratar(
        RespostaOpcao(opcao_id="9", texto="9"),
        criar_estado("escolha"),
        criar_contexto(),
    )

    assert isinstance(resultado, Ok)
    assert isinstance(resultado.valor[0], Perguntar)
    assert resultado.valor[1] == SalvarEstado(
        fluxo="nota_rapida", passo="escolha", dados={}
    )
    assert fake.chamadas == []


async def test_erro_ao_criar_nota_e_devolvido_sem_confirmar() -> None:
    erro = Erro(codigo="nota.falha", mensagem="Não deu para salvar agora.")
    fake = CriarNotaFake(resultado=Err([erro]))
    fluxo = FluxoNotaRapida(fake)

    resultado = await fluxo.tratar(
        criar_mensagem("comprar leite"), criar_estado("nota"), criar_contexto()
    )

    assert resultado == Err([erro])
    assert fake.chamadas == [(USUARIO_ID, "comprar leite")]


async def test_nota_vazia_nao_chama_criar_nota_e_pede_de_novo() -> None:
    fake = CriarNotaFake()
    fluxo = FluxoNotaRapida(fake)

    resultado = await fluxo.tratar(
        criar_mensagem("   "), criar_estado("nota"), criar_contexto()
    )

    assert resultado == Ok(
        [
            EnviarTexto(ChaveTexto("referencia.pedir_nota")),
            SalvarEstado(fluxo="nota_rapida", passo="nota", dados={}),
        ]
    )
    assert fake.chamadas == []
