"""Testes unitários do fluxo de lembrete: toque com Fiz / Adiar 15 min / Hoje não."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import pytest

from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.entrada import EventoProativo
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    TOQUES_MAXIMOS,
    LembreteAtivo,
    OcorrenciaLembrada,
    contar_ausencias,
)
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
        if chave == "lembrete.espacamento_recuperacao_minutos":
            return "10"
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
        self.historico_toques: list[
            tuple[UsuarioId, UUID, int, datetime, datetime | None]
        ] = []  # (usuario_id, tarefa_id, toque, lembrete_em, lembrete_respondido_em)

    async def registrar_toque(
        self, usuario_id: UsuarioId, tarefa_id: UUID, toque: int, agora: datetime
    ) -> str | None:
        self.registros.append((usuario_id, tarefa_id, toque, agora))
        if tarefa_id in self.descartados:
            return None
        # Registra no histórico para contar sem resposta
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
        # Atualiza o histórico
        for i, (u, t, toque, lembrete_em, respondido_em) in enumerate(self.historico_toques):
            if u == usuario_id and t == tarefa_id and respondido_em is None:
                self.historico_toques[i] = (u, t, toque, lembrete_em, agora)
                break
        return True

    async def reservar_recuperacao(
        self,
        usuario_id: UsuarioId,
        tarefa_id: UUID,
        toque: int,
        agora: datetime,
        espacamento: timedelta,
        limite: datetime,
    ) -> datetime | None:
        return agora

    async def contar_sem_resposta_consecutivas(
        self, usuario_id: UsuarioId, tarefa_id_atual: UUID | None, agora: datetime
    ) -> int:
        ocorrencias = [
            OcorrenciaLembrada(toque, lembrete_em, respondido_em)
            for u, tarefa_id, toque, lembrete_em, respondido_em in self.historico_toques
            if u == usuario_id and tarefa_id != tarefa_id_atual
        ]
        ocorrencias.sort(key=lambda o: o.lembrete_em, reverse=True)
        return contar_ausencias(ocorrencias, agora)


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


def _somente_registrar_evento(
    tipo: str, dados: dict[str, str | int | bool] | None = None
) -> list[Acao]:
    return [RegistrarEvento(TipoEvento(tipo), dados or {})]


def _tem_salvar_ou_limpar(acoes: list[Acao]) -> bool:
    return any(isinstance(a, SalvarEstado | LimparEstado) for a in acoes)


@pytest.mark.asyncio
async def test_toque_1_pergunta_envia_e_agenda_toque_2_em_30_min() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(
        await fluxo.iniciar(
            _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
            _contexto(),
        )
    )
    perguntas = [a for a in acoes if isinstance(a, Perguntar)]
    assert len(perguntas) == 1
    assert perguntas[0].chave == ChaveTexto("lembrete.toque_1")
    assert perguntas[0].opcoes == (
        ChaveTexto("lembrete.opcao_fiz"),
        ChaveTexto("lembrete.opcao_adiar"),
        ChaveTexto("lembrete.opcao_hoje_nao"),
    )
    assert perguntas[0].variaveis == {"tarefa": "Tarefa de teste"}
    assert perguntas[0].expira_em == AGORA + timedelta(hours=12)
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.enviado"), {"toque": 1, "recuperado": False})
    ]
    agendados = [a for a in acoes if isinstance(a, Agendar)]
    assert len(agendados) == 1
    assert agendados[0].chave == f"lembrete.{TAREFA_ID}.2"
    assert agendados[0].quando == AGORA + timedelta(minutes=30)
    assert agendados[0].fluxo == "lembrete"
    assert agendados[0].tipo == "lembrete.toque"
    assert agendados[0].dados == {
        "tarefa_id": str(TAREFA_ID),
        "toque": 2,
        "devido_em": (AGORA + timedelta(minutes=30)).isoformat(),
    }
    assert porta.registros == [(USUARIO_ID, TAREFA_ID, 1, AGORA)]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_toque_3_nao_agenda_proximo_toque() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(
        await fluxo.iniciar(
            _evento(dados=_dados_toque(toque=3, devido_em=AGORA.isoformat())), _contexto()
        )
    )
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_toque_recusado_registra_descartado() -> None:
    porta = _PortaFake()
    porta.descartados.add(TAREFA_ID)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_evento(dados=_dados_toque()), _contexto()))
    assert acoes == _somente_registrar_evento("lembrete.descartado", {"toque": 1})
    assert porta.registros == [(USUARIO_ID, TAREFA_ID, 1, AGORA)]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_atraso_de_2h01_expira_sem_registrar_toque() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    devido_em = (AGORA - timedelta(hours=2, minutes=1)).isoformat()
    acoes = _acoes(
        await fluxo.iniciar(_evento(dados=_dados_toque(devido_em=devido_em)), _contexto())
    )
    assert acoes == _somente_registrar_evento("lembrete.expirado", {"toque": 1})
    assert porta.registros == []
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_atraso_de_1h59_envia_o_toque() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    devido_em = (AGORA - timedelta(hours=1, minutes=59)).isoformat()
    acoes = _acoes(
        await fluxo.iniciar(_evento(dados=_dados_toque(devido_em=devido_em)), _contexto())
    )
    assert any(isinstance(a, Perguntar) for a in acoes)
    assert porta.registros == [(USUARIO_ID, TAREFA_ID, 1, AGORA)]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tipo", "dados"),
    [
        ("outro.tipo", _dados_toque()),
        ("lembrete.toque", {**_dados_toque(), "tarefa_id": "não-é-uuid"}),
        ("lembrete.toque", {**_dados_toque(), "toque": 0}),
        ("lembrete.toque", {**_dados_toque(), "toque": 4}),
        ("lembrete.toque", {**_dados_toque(), "toque": "1"}),
        ("lembrete.toque", {**_dados_toque(), "devido_em": 123}),
        ("lembrete.toque", {"toque": 1}),
    ],
)
async def test_dados_invalidos_registra_invalido(tipo: str, dados: DadosEstado) -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_evento(tipo=tipo, dados=dados), _contexto()))
    assert acoes == _somente_registrar_evento("lembrete.invalido")
    assert porta.registros == []
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_mensagem_recebida_sem_estado_retorna_vazio() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    resultado = await fluxo.iniciar(_msg("oi"), _contexto())
    assert isinstance(resultado, Ok)
    assert resultado.valor == []
    assert not _tem_salvar_ou_limpar(resultado.valor)


@pytest.mark.asyncio
async def test_opcao_fora_de_um_dois_tres_retorna_vazio() -> None:
    porta = _PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("9"), _contexto()))
    assert acoes == []
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_resposta_sem_lembrete_recente_avisa_nada_pendente() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("1"), _contexto()))
    assert acoes == [EnviarTexto(ChaveTexto("lembrete.nada_pendente"))]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_fiz_toque_1_conclui_cancela_toque_2_e_confirma() -> None:
    porta = _PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("1"), _contexto()))
    assert porta.concluidas == [(USUARIO_ID, TAREFA_ID, AGORA)]
    cancelados = [a for a in acoes if isinstance(a, Cancelar)]
    assert [c.chave for c in cancelados] == [
        f"lembrete.{TAREFA_ID}.2",
        f"lembrete.{TAREFA_ID}.2.adiado",
        f"lembrete.{TAREFA_ID}.2.recuperado1",
        f"lembrete.{TAREFA_ID}.2.recuperado2",
    ]
    assert EnviarTexto(ChaveTexto("lembrete.fiz")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "fiz", "toque": 1})
    ]
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_adiar_toque_1_cancela_agenda_adiado_e_confirma() -> None:
    porta = _PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
    cancelados = [a for a in acoes if isinstance(a, Cancelar)]
    assert [c.chave for c in cancelados] == [
        f"lembrete.{TAREFA_ID}.2",
        f"lembrete.{TAREFA_ID}.2.adiado",
        f"lembrete.{TAREFA_ID}.2.recuperado1",
        f"lembrete.{TAREFA_ID}.2.recuperado2",
    ]
    agendados = [a for a in acoes if isinstance(a, Agendar)]
    assert len(agendados) == 1
    assert agendados[0].chave == f"lembrete.{TAREFA_ID}.2.adiado"
    assert agendados[0].quando == AGORA + timedelta(minutes=15)
    assert agendados[0].fluxo == "lembrete"
    assert agendados[0].tipo == "lembrete.toque"
    assert agendados[0].dados == {
        "tarefa_id": str(TAREFA_ID),
        "toque": 2,
        "devido_em": (AGORA + timedelta(minutes=15)).isoformat(),
    }
    assert EnviarTexto(ChaveTexto("lembrete.adiado")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "adiar", "toque": 1})
    ]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_adiar_toque_3_nao_agenda_nem_cancela() -> None:
    porta = _PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=3)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("2"), _contexto()))
    assert not any(isinstance(a, Cancelar) for a in acoes)
    assert not any(isinstance(a, Agendar) for a in acoes)
    assert EnviarTexto(ChaveTexto("lembrete.sem_mais_toques")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "adiar", "toque": 3})
    ]
    assert not _tem_salvar_ou_limpar(acoes)


@pytest.mark.asyncio
async def test_hoje_nao_encerra_cancela_e_confirma() -> None:
    porta = _PortaFake()
    porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=2)
    fluxo = FluxoLembrete(porta, _ConfigFake())
    acoes = _acoes(await fluxo.iniciar(_opcao("3"), _contexto()))
    assert porta.encerradas == [(USUARIO_ID, TAREFA_ID)]
    cancelados = [a for a in acoes if isinstance(a, Cancelar)]
    assert [c.chave for c in cancelados] == [
        f"lembrete.{TAREFA_ID}.3",
        f"lembrete.{TAREFA_ID}.3.adiado",
        f"lembrete.{TAREFA_ID}.3.recuperado1",
        f"lembrete.{TAREFA_ID}.3.recuperado2",
    ]
    assert EnviarTexto(ChaveTexto("lembrete.hoje_nao")) in acoes
    eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
    assert eventos == [
        RegistrarEvento(TipoEvento("lembrete.respondido"), {"resposta": "hoje_nao", "toque": 2})
    ]
    assert not _tem_salvar_ou_limpar(acoes)


def test_todas_as_chaves_de_texto_renderizam() -> None:
    textos = Textos.carregar()
    variaveis = {"tarefa": "Lembrar de tomar água"}
    for chave in (
        "lembrete.toque_1",
        "lembrete.toque_2",
        "lembrete.toque_3",
        "lembrete.opcao_fiz",
        "lembrete.opcao_adiar",
        "lembrete.opcao_hoje_nao",
        "lembrete.fiz",
        "lembrete.adiado",
        "lembrete.sem_mais_toques",
        "lembrete.hoje_nao",
        "lembrete.nada_pendente",
    ):
        resultado = textos.renderizar(ChaveTexto(chave), variaveis)
        assert isinstance(resultado, Ok), f"chave não renderizou: {chave}"


def test_nome_e_passos_vazios() -> None:
    porta = _PortaFake()
    fluxo = FluxoLembrete(porta, _ConfigFake())
    assert fluxo.nome == "lembrete"
    assert fluxo.passos == {}
    assert issubclass(FluxoLembrete, type(fluxo))
    # o fluxo só importa de tehia.shared: verificado na leitura do módulo
    assert TOQUES_MAXIMOS == 3


class TestTetoRitmo:
    """Após 2 ocorrências sem resposta, usa o intervalo reduzido."""

    @pytest.mark.asyncio
    async def test_dois_sem_resposta_usa_intervalo_reduzido(self) -> None:
        """Duas ocorrências consecutivas ENCERRADAS sem resposta ativam intervalo reduzido."""
        porta = _PortaFake()
        # Simula histórico: duas tarefas com 3 toques (ocorrências encerradas) sem resposta
        tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
        tarefa_2 = UUID("33333333-3333-3333-3333-333333333333")
        porta.historico_toques = [
            (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # toque 3 = encerrada
            (USUARIO_ID, tarefa_2, 3, AGORA - timedelta(hours=2), None),  # toque 3 = encerrada
        ]
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        # Config com intervalo reduzido de 60 min
        fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=60))
        acoes = _acoes(
            await fluxo.iniciar(
                _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
                _contexto(),
            )
        )
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        assert len(agendados) == 1
        # Deve agendar com 60 min, não 30 min
        assert agendados[0].quando == AGORA + timedelta(minutes=60)
        # Deve registrar evento ritmo_reduzido
        eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
        ritmo_eventos = [e for e in eventos if e.tipo == "lembrete.ritmo_reduzido"]
        assert len(ritmo_eventos) == 1
        assert ritmo_eventos[0].dados["intervalo_minutos"] == 60
        # 2 anteriores encerradas sem resposta (toque atual excluído) = 2
        assert ritmo_eventos[0].dados["sem_resposta_consecutivas"] == 2

    @pytest.mark.asyncio
    async def test_um_sem_resposta_mantem_intervalo_normal(self) -> None:
        """Uma única ocorrência encerrada sem resposta não ativa ritmo reduzido."""
        porta = _PortaFake()
        # Apenas uma ocorrência anterior encerrada sem resposta
        tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
        porta.historico_toques = [
            (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # toque 3 = encerrada
        ]
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=60))
        acoes = _acoes(
            await fluxo.iniciar(
                _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
                _contexto(),
            )
        )
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        assert len(agendados) == 1
        # Deve manter 30 min: apenas 1 ocorrência encerrada sem resposta (< 2)
        assert agendados[0].quando == AGORA + timedelta(minutes=30)
        # Não deve registrar evento ritmo_reduzido
        eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
        ritmo_eventos = [e for e in eventos if e.tipo == "lembrete.ritmo_reduzido"]
        assert len(ritmo_eventos) == 0

    @pytest.mark.asyncio
    async def test_resposta_zera_sequencia_sem_resposta(self) -> None:
        """Qualquer resposta (Fiz, Adiar, Hoje não) zera a sequência sem resposta."""
        porta = _PortaFake()
        # Histórico com 2 encerradas sem resposta, mas a mais recente teve resposta
        tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
        tarefa_2 = UUID("33333333-3333-3333-3333-333333333333")
        porta.historico_toques = [
            (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # encerrada sem resposta
            (
                USUARIO_ID,
                tarefa_2,
                3,
                AGORA - timedelta(hours=2),
                AGORA - timedelta(minutes=30),
            ),  # encerrada COM resposta
        ]
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=60))
        acoes = _acoes(
            await fluxo.iniciar(
                _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
                _contexto(),
            )
        )
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        assert len(agendados) == 1
        # Deve manter 30 min porque a sequência foi quebrada pela resposta
        assert agendados[0].quando == AGORA + timedelta(minutes=30)
        eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
        ritmo_eventos = [e for e in eventos if e.tipo == "lembrete.ritmo_reduzido"]
        assert len(ritmo_eventos) == 0

    @pytest.mark.asyncio
    async def test_parametro_ausente_mantem_30_min_e_registra_evento(self) -> None:
        """Parâmetro ausente mantém 30 min e registra evento ritmo_sem_parametro."""
        porta = _PortaFake()
        tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
        tarefa_2 = UUID("33333333-3333-3333-3333-333333333333")
        porta.historico_toques = [
            (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # encerrada
            (USUARIO_ID, tarefa_2, 3, AGORA - timedelta(hours=2), None),  # encerrada
        ]
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        # Config SEM intervalo reduzido
        fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=None))
        acoes = _acoes(
            await fluxo.iniciar(
                _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
                _contexto(),
            )
        )
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        assert len(agendados) == 1
        assert agendados[0].quando == AGORA + timedelta(minutes=30)
        # Deve registrar evento ritmo_sem_parametro
        eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
        sem_param = [e for e in eventos if e.tipo == "lembrete.ritmo_sem_parametro"]
        assert len(sem_param) == 1
        # 2 anteriores encerradas sem resposta = 2
        assert sem_param[0].dados["sem_resposta_consecutivas"] == 2

    @pytest.mark.asyncio
    async def test_parametro_invalido_menor_igual_30_mantem_30_e_registra_evento(self) -> None:
        """Parâmetro <= 30 mantém 30 min e registra evento ritmo_sem_parametro."""
        porta = _PortaFake()
        tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
        tarefa_2 = UUID("33333333-3333-3333-3333-333333333333")
        porta.historico_toques = [
            (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # encerrada
            (USUARIO_ID, tarefa_2, 3, AGORA - timedelta(hours=2), None),  # encerrada
        ]
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=1)
        # Config com intervalo reduzido inválido (30)
        fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=30))
        acoes = _acoes(
            await fluxo.iniciar(
                _evento(dados=_dados_toque(toque=1, devido_em=AGORA.isoformat())),
                _contexto(),
            )
        )
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        assert len(agendados) == 1
        assert agendados[0].quando == AGORA + timedelta(minutes=30)
        eventos = [a for a in acoes if isinstance(a, RegistrarEvento)]
        sem_param = [e for e in eventos if e.tipo == "lembrete.ritmo_sem_parametro"]
        assert len(sem_param) == 1

    @pytest.mark.asyncio
    async def test_limite_tres_toques_vale_com_ritmo_reduzido(self) -> None:
        """Limite de 3 toques continua valendo mesmo com ritmo reduzido."""
        porta = _PortaFake()
        tarefa_1 = UUID("22222222-2222-2222-2222-222222222222")
        tarefa_2 = UUID("33333333-3333-3333-3333-333333333333")
        porta.historico_toques = [
            (USUARIO_ID, tarefa_1, 3, AGORA - timedelta(hours=3), None),  # encerrada
            (USUARIO_ID, tarefa_2, 3, AGORA - timedelta(hours=2), None),  # encerrada
        ]
        porta.recente = LembreteAtivo(tarefa_id=TAREFA_ID, toque=3)
        fluxo = FluxoLembrete(porta, _ConfigFake(intervalo_reduzido=60))
        acoes = _acoes(
            await fluxo.iniciar(
                _evento(dados=_dados_toque(toque=3, devido_em=AGORA.isoformat())),
                _contexto(),
            )
        )
        # Toque 3 não deve agendar próximo
        agendados = [a for a in acoes if isinstance(a, Agendar)]
        assert len(agendados) == 0
        # Deve enviar a pergunta do toque 3 (com opções)
        perguntas = [a for a in acoes if isinstance(a, Perguntar)]
        assert len(perguntas) == 1
        assert perguntas[0].chave == ChaveTexto("lembrete.toque_3")
