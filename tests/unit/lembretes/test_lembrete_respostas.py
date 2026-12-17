"""Testes unitários de tabela: respostas ao lembrete (1/2/3, voto,
expirada, duplicada, limite 3 toques)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest
from tests.fakes.perguntas import FakePerguntas

from tehia.modulos.conversa.app.etapa_opcao import EtapaOpcao
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    RegistrarEvento,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    TETO_SEM_RESPOSTA,
    TOQUES_MAXIMOS,
    LembreteAtivo,
    ProximoToque,
)
from tehia.shared.portas.perguntas import PerguntaAberta
from tehia.shared.resultado import Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
TAREFA_ID = UUID("11111111-1111-1111-1111-111111111111")


class _ConfigFake(LeituraConfiguracaoPort):
    """Fake de configuração para testes."""

    def __init__(self, intervalo_reduzido: int | None = None) -> None:
        self._intervalo_reduzido = intervalo_reduzido

    def get(self, chave: str) -> str | None:
        if chave == "lembrete.intervalo_reduzido_minutos" and self._intervalo_reduzido is not None:
            return str(self._intervalo_reduzido)
        return None


class _PortaFake:
    """Fake da porta LembretesTarefasPort definida no próprio arquivo de teste."""

    def __init__(self) -> None:
        self.registros: list[tuple[UsuarioId, UUID, int, datetime]] = []
        self.texto_por_tarefa: dict[UUID, str] = {}
        self.descartados: set[UUID] = set()
        self.concluidas: list[tuple[UsuarioId, UUID, datetime]] = []
        self.encerradas: list[tuple[UsuarioId, UUID]] = []
        self.recente: LembreteAtivo | None = None
        self.respostas: list[tuple[UsuarioId, UUID, datetime]] = []
        self.historico_toques: list[tuple[UsuarioId, UUID, int, datetime, datetime | None]] = []

    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        self.registros.append((usuario_id, tarefa_id, toque, agora))
        if tarefa_id in self.descartados:
            return None
        self.historico_toques.append((usuario_id, tarefa_id, toque, agora, None))
        return self.texto_por_tarefa.get(tarefa_id, "Tarefa de teste")

    async def lembrete_recente(self, usuario_id: UsuarioId) -> LembreteAtivo | None:
        return self.recente

    async def concluir_lembrada(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        self.concluidas.append((usuario_id, tarefa_id, agora))
        return True

    async def encerrar_toques(self, usuario_id: UsuarioId, tarefa_id: UUID) -> None:
        self.encerradas.append((usuario_id, tarefa_id))

    async def registrar_resposta(
        self, usuario_id: UsuarioId, tarefa_id: UUID, agora: datetime
    ) -> bool:
        self.respostas.append((usuario_id, tarefa_id, agora))
        for i, (u, t, toque, lembrete_em, respondido_em) in enumerate(self.historico_toques):
            if u == usuario_id and t == tarefa_id and respondido_em is None:
                self.historico_toques[i] = (u, t, toque, lembrete_em, agora)
                break
        return True

    async def contar_sem_resposta_consecutivas(self, usuario_id: UsuarioId) -> int:
        toques_usuario = [
            (tarefa_id, toque, lembrete_em, respondido_em)
            for (u, tarefa_id, toque, lembrete_em, respondido_em) in self.historico_toques
            if u == usuario_id
        ]
        toques_usuario.sort(key=lambda x: x[2], reverse=True)
        contador = 0
        for _, _, _, respondido_em in toques_usuario:
            if respondido_em is not None:
                break
            contador += 1
        return contador

    def calcular_proximo_toque(
        self,
        toque_atual: int,
        sem_resposta_consecutivas: int,
        intervalo_reduzido_minutos: int | None,
    ) -> ProximoToque | None:
        if toque_atual >= TOQUES_MAXIMOS:
            return None
        proximo_toque = toque_atual + 1
        if (
            sem_resposta_consecutivas >= TETO_SEM_RESPOSTA
            and intervalo_reduzido_minutos is not None
        ):
            intervalo = intervalo_reduzido_minutos
        else:
            intervalo = 30
        return ProximoToque(
            toque=proximo_toque,
            intervalo_minutos=intervalo,
            devido_em=datetime.min.replace(tzinfo=UTC),
        )


def _contexto(agora: datetime = AGORA) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID,
            status="ativo",
            fuso="America/Sao_Paulo",
            destino="destino-de-teste",
        ),
        agora=agora,
        id_entrada="e1",
        flags={},
    )


def _evento(
    tipo: str = "lembrete.toque",
    dados: DadosEstado | None = None,
) -> EventoProativo:
    return EventoProativo(
        id_evento="ev1",
        usuario_id=USUARIO_ID,
        fluxo="lembrete",
        tipo=tipo,
        dados=dados if dados is not None else {},
        disparado_em=AGORA,
    )


def _dados_toque(toque: int = 1, devido_em: str | None = None) -> DadosEstado:
    dados: dict[str, str | int | bool | None] = {"tarefa_id": str(TAREFA_ID), "toque": toque}
    if devido_em is not None:
        dados["devido_em"] = devido_em
    return dados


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


def _opcao(opcao_id: str, texto: str = "qualquer") -> RespostaOpcao:
    return RespostaOpcao(opcao_id=opcao_id, texto=texto)


def _acoes(resultado: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(resultado, Ok)
    return list(resultado.valor)


def _tem_salvar_ou_limpar(acoes: list[Acao]) -> bool:
    return any(isinstance(a, SalvarEstado | LimparEstado) for a in acoes)


def _registro_com_fluxo(fluxo: FluxoLembrete) -> RegistroFluxos:
    return RegistroFluxos(fluxos=[fluxo])


def _criar_pergunta(
    perguntas: FakePerguntas,
    pergunta_id: PerguntaId,
    criado_em: datetime,
    expira_em: datetime,
    respondida_em: datetime | None = None,
) -> None:
    """Cria uma pergunta aberta no FakePerguntas."""
    perguntas._perguntas[pergunta_id] = PerguntaAberta(
        pergunta_id=pergunta_id,
        usuario_id=USUARIO_ID,
        fluxo="lembrete",
        opcoes=("Fiz", "Adiar 15 min", "Hoje não"),
        criada_em=criado_em,
        expira_em=expira_em,
        respondida_em=respondida_em,
    )


class TestRespostasPorTextoNumerado:
    """Tabela: respostas 1, 2, 3 via texto numerado (MensagemRecebida)."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("texto", "escolha_esperada", "descricao"),
        [
            ("1", "fiz", "resposta 1 = Fiz"),
            ("2", "adiar", "resposta 2 = Adiar 15 min"),
            ("3", "hoje_nao", "resposta 3 = Hoje não"),
        ],
    )
    async def test_resposta_texto_numerado(
        self, texto: str, escolha_esperada: str, descricao: str
    ) -> None:
        porta = _PortaFake()
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake())
        registro = _registro_com_fluxo(fluxo)

        perguntas = FakePerguntas()
        pergunta_id = PerguntaId(uuid4())
        _criar_pergunta(perguntas, pergunta_id, AGORA, AGORA + timedelta(hours=12))

        etapa = EtapaOpcao(registro=registro, perguntas=perguntas)

        decisao = await etapa.aplicar(_msg(texto), None, _contexto())
        assert decisao is not None
        assert decisao.etapa == "opcao"

        eventos = [a for a in decisao.acoes if isinstance(a, RegistrarEvento)]
        assert any(e.tipo == "lembrete.respondido" for e in eventos)
        respondido = next(e for e in eventos if e.tipo == "lembrete.respondido")
        assert respondido.dados.get("resposta") == escolha_esperada
        assert respondido.dados.get("toque") == 1
        assert not _tem_salvar_ou_limpar(decisao.acoes)


class TestRespostasPorVoto:
    """Tabela: respostas 1, 2, 3 via voto (RespostaOpcao com id da pergunta)."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("opcao_id", "texto_voto", "escolha_esperada", "descricao"),
        [
            ("1", "Fiz", "fiz", "voto 1 = Fiz"),
            ("2", "Adiar 15 min", "adiar", "voto 2 = Adiar 15 min"),
            ("3", "Hoje não", "hoje_nao", "voto 3 = Hoje não"),
        ],
    )
    async def test_resposta_voto(
        self, opcao_id: str, texto_voto: str, escolha_esperada: str, descricao: str
    ) -> None:
        porta = _PortaFake()
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake())
        acoes = _acoes(await fluxo.iniciar(_opcao(opcao_id, texto_voto), _contexto()))
        eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
        assert any(e.tipo == "lembrete.respondido" for e in eventos)
        respondido = next(e for e in eventos if e.tipo == "lembrete.respondido")
        assert respondido.dados.get("resposta") == escolha_esperada
        assert respondido.dados.get("toque") == 1
        assert not _tem_salvar_ou_limpar(acoes)


class TestPerguntaExpirada:
    """Pergunta expirada não conclui tarefa nem agenda toque."""

    @pytest.mark.asyncio
    async def test_pergunta_expirada_nao_conclui_nem_agenda(self) -> None:
        porta = _PortaFake()
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake())
        registro = _registro_com_fluxo(fluxo)

        # Pergunta criada há 13 horas (expirada, validade = 12h)
        expira_em = AGORA - timedelta(hours=1)
        perguntas = FakePerguntas()
        pergunta_id = PerguntaId(uuid4())
        _criar_pergunta(
            perguntas,
            pergunta_id,
            AGORA - timedelta(hours=13),
            expira_em,
        )

        etapa = EtapaOpcao(registro=registro, perguntas=perguntas)

        # Voto na pergunta expirada
        decisao = await etapa.aplicar(_opcao(str(pergunta_id), "1"), None, _contexto())
        assert decisao is not None
        # Deve retornar evento ignorada "expirada"
        eventos = [a for a in decisao.acoes if isinstance(a, RegistrarEvento)]
        assert any(e.tipo == "opcao.ignorada" for e in eventos)
        ignorada = next(e for e in eventos if e.tipo == "opcao.ignorada")
        assert ignorada.dados.get("motivo") == "expirada"
        # Não deve concluir nem agendar
        assert porta.concluidas == []
        assert not any(isinstance(a, Agendar) for a in decisao.acoes)
        assert not any(isinstance(a, Cancelar) for a in decisao.acoes)


class TestRespostaDuplicada:
    """Segunda resposta à mesma pergunta não conclui tarefa nem agenda toque."""

    @pytest.mark.asyncio
    async def test_segunda_resposta_mesma_pergunta_nao_conclui_nem_agenda(self) -> None:
        porta = _PortaFake()
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake())
        registro = _registro_com_fluxo(fluxo)

        perguntas = FakePerguntas()
        pergunta_id = PerguntaId(uuid4())
        _criar_pergunta(
            perguntas,
            pergunta_id,
            AGORA,
            AGORA + timedelta(hours=12),
            respondida_em=AGORA,  # já respondida
        )

        etapa = EtapaOpcao(registro=registro, perguntas=perguntas)

        # Primeira "resposta" (simulada como já respondida)
        decisao = await etapa.aplicar(_opcao(str(pergunta_id), "1"), None, _contexto())
        assert decisao is not None
        eventos = [a for a in decisao.acoes if isinstance(a, RegistrarEvento)]
        assert any(e.tipo == "opcao.ignorada" for e in eventos)
        ignorada = next(e for e in eventos if e.tipo == "opcao.ignorada")
        assert ignorada.dados.get("motivo") == "ja_respondida"
        # Não deve concluir nem agendar
        assert porta.concluidas == []
        assert not any(isinstance(a, Agendar) for a in decisao.acoes)
        assert not any(isinstance(a, Cancelar) for a in decisao.acoes)


class TestLimiteTresToques:
    """Nenhuma sequência de adiamentos gera agendamento de um quarto toque."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize("toque_inicial", [1, 2, 3])
    async def test_adiar_toque_nao_gera_quarto_toque(self, toque_inicial: int) -> None:
        porta = _PortaFake()
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=toque_inicial)
        fluxo = FluxoLembrete(porta, _ConfigFake())
        acoes = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        # Se toque_inicial == 3, não agenda nada
        if toque_inicial >= TOQUES_MAXIMOS:
            assert agendados == []
            # Deve enviar "sem_mais_toques"
            assert any(
                isinstance(a, EnviarTexto) and a.chave == ChaveTexto("lembrete.sem_mais_toques")
                for a in acoes
            )
        else:
            # Agenda apenas o próximo (toque_inicial + 1), nunca o quarto
            assert len(agendados) == 1
            toque_valor = agendados[0].dados["toque"]
            assert isinstance(toque_valor, int)
            toque_agendado = toque_valor
            assert toque_agendado == toque_inicial + 1
            assert toque_agendado <= TOQUES_MAXIMOS
        assert not _tem_salvar_ou_limpar(acoes)

    @pytest.mark.asyncio
    async def test_sequencia_adiar_toque_1_2_3_nao_gera_quarto(self) -> None:
        """Simula sequência: adiar toque 1 -> adiar toque 2 -> adiar toque 3."""
        porta = _PortaFake()
        fluxo = FluxoLembrete(porta, _ConfigFake())

        # Toque 1: adiar
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        acoes1 = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
        agendados1 = [a for a in acoes1 if isinstance(a, Agendar)]
        assert len(agendados1) == 1
        assert agendados1[0].dados["toque"] == 2

        # Toque 2: adiar
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=2)
        acoes2 = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
        agendados2 = [a for a in acoes2 if isinstance(a, Agendar)]
        assert len(agendados2) == 1
        assert agendados2[0].dados["toque"] == 3

        # Toque 3: adiar -> não agenda nada
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=3)
        acoes3 = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
        agendados3 = [a for a in acoes3 if isinstance(a, Agendar)]
        assert agendados3 == []
        assert any(
            isinstance(a, EnviarTexto) and a.chave == ChaveTexto("lembrete.sem_mais_toques")
            for a in acoes3
        )


class TestEtapaOpcaoComFluxoLembreteReal:
    """Integração: EtapaOpcao real com FluxoLembrete real via voto."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("opcao_id", "texto_voto", "escolha_esperada", "deve_agendar_proximo"),
        [
            ("1", "Fiz", "fiz", False),  # Fiz conclui, cancela futuros
            ("2", "Adiar 15 min", "adiar", True),  # Adiar agenda próximo
            ("3", "Hoje não", "hoje_nao", False),  # Hoje não encerra
        ],
    )
    async def test_voto_etapa_opcao_entrega_ao_fluxo(
        self,
        opcao_id: str,
        texto_voto: str,
        escolha_esperada: str,
        deve_agendar_proximo: bool,
    ) -> None:
        porta = _PortaFake()
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake())
        registro = _registro_com_fluxo(fluxo)

        perguntas = FakePerguntas()
        pergunta_id = PerguntaId(uuid4())
        _criar_pergunta(
            perguntas,
            pergunta_id,
            AGORA,
            AGORA + timedelta(hours=12),
        )

        etapa = EtapaOpcao(registro=registro, perguntas=perguntas)

        decisao = await etapa.aplicar(_opcao(str(pergunta_id), texto_voto), None, _contexto())
        assert decisao is not None
        assert decisao.etapa == "opcao"

        eventos = [a for a in decisao.acoes if isinstance(a, RegistrarEvento)]
        assert any(e.tipo == "lembrete.respondido" for e in eventos)
        respondido = next(e for e in eventos if e.tipo == "lembrete.respondido")
        assert respondido.dados.get("resposta") == escolha_esperada
        assert respondido.dados.get("toque") == 1

        agendados = [a for a in decisao.acoes if isinstance(a, Agendar)]
        if deve_agendar_proximo:
            assert len(agendados) == 1
            assert agendados[0].dados["toque"] == 2
        else:
            assert agendados == []

        assert not _tem_salvar_ou_limpar(decisao.acoes)
