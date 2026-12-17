"""Testes para a funcionalidade de mudança de peso na captura de tarefas."""

from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.modulos.captura.tarefa.dominio.tarefa import (
    NovaTarefa,
    StatusTarefa,
    Tarefa,
    TarefaId,
)
from tehia.modulos.conversa.textos import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    EnviarTexto,
    Perguntar,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado

AGORA = datetime(2026, 12, 12, 12, 0, tzinfo=UTC)
USUARIO_ID = UsuarioId(uuid4())
AMANHA = datetime.fromisoformat("2026-12-13T09:00:00-03:00")


class ExtratorFake:
    def __init__(self, resultado: Resultado[list[TarefaExtraida], Erro]) -> None:
        self._resultado = resultado
        self.chamadas: list[tuple[UsuarioId, str]] = []

    async def executar(
        self, usuario_id: UsuarioId, texto: str, agora: datetime | None = None
    ) -> Resultado[list[TarefaExtraida], Erro]:
        self.chamadas.append((usuario_id, texto))
        return self._resultado


class RepositorioFake:
    def __init__(self) -> None:
        self.criadas: list[tuple[UsuarioId, list[NovaTarefa], datetime]] = []

    async def criar(
        self, usuario_id: UsuarioId, tarefas: Sequence[NovaTarefa], agora: datetime
    ) -> list[Tarefa]:
        self.criadas.append((usuario_id, list(tarefas), agora))
        return [
            Tarefa(
                id=TarefaId(uuid4()),
                usuario_id=usuario_id,
                texto=t.texto,
                origem=t.origem,
                status=StatusTarefa.PENDENTE,
                peso=t.peso,
                quando=t.quando,
                criada_em=agora,
            )
            for t in tarefas
        ]

    async def por_id(self, tarefa_id: TarefaId) -> Tarefa | None:
        return None

    async def listar_pendentes(self, usuario_id: UsuarioId) -> list[Tarefa]:
        return []

    async def marcar_status(
        self, usuario_id: UsuarioId, tarefa_id: TarefaId, status: StatusTarefa
    ) -> bool:
        return False


def _tarefas_duas() -> list[TarefaExtraida]:
    return [
        TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3),
        TarefaExtraida(descricao="Comprar pão", quando=None, peso=1),
    ]


def _tarefa_uma() -> list[TarefaExtraida]:
    return [TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3)]


def _fluxo(
    tarefas: list[TarefaExtraida] | None = None, erro: bool = False
) -> tuple[FluxoCaptura, ExtratorFake, RepositorioFake]:
    resultado: Resultado[list[TarefaExtraida], Erro] = (
        Err(Erro("captura.ia_falhou", "falhou"))
        if erro
        else Ok(tarefas if tarefas is not None else _tarefas_duas())
    )
    extrator = ExtratorFake(resultado)
    repo = RepositorioFake()
    return FluxoCaptura(extrator, repo), extrator, repo


def _contexto(agora: datetime = AGORA) -> Contexto:
    return Contexto(
        usuario=UsuarioContexto(
            id=USUARIO_ID, status="ativo", fuso="America/Sao_Paulo", destino="destino-de-teste"
        ),
        agora=agora,
        id_entrada="m1",
        flags={},
    )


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


def _resposta(opcao_id: str, texto: str = "") -> RespostaOpcao:
    return RespostaOpcao(opcao_id=opcao_id, texto=texto)


def _estado(passo: str, dados: DadosEstado) -> EstadoConversa:
    return EstadoConversa(
        usuario_id=USUARIO_ID,
        fluxo="captura",
        passo=passo,
        dados=dados,
        atualizado_em=AGORA,
        expira_em=AGORA + timedelta(hours=24),
    )


def _acoes(r: Resultado[list[Acao], list[Erro]]) -> list[Acao]:
    assert isinstance(r, Ok)
    return r.valor


def _chaves(lista: list[Acao]) -> list[str]:
    return [a.chave for a in lista if isinstance(a, EnviarTexto)]


def _textos(lista: list[Acao]) -> list[EnviarTexto]:
    return [a for a in lista if isinstance(a, EnviarTexto)]


def _perguntas(lista: list[Acao]) -> list[Perguntar]:
    return [a for a in lista if isinstance(a, Perguntar)]


def _salvo(lista: list[Acao]) -> SalvarEstado:
    encontrados = [a for a in lista if isinstance(a, SalvarEstado)]
    assert len(encontrados) == 1
    return encontrados[0]


async def _confirmacao(
    fluxo: FluxoCaptura, tarefas: list[TarefaExtraida] | None = None
) -> tuple[list[Acao], EstadoConversa]:
    acoes = _acoes(await fluxo.iniciar(_msg("texto qualquer"), _contexto()))
    salvo = _salvo(acoes)
    return acoes, _estado(salvo.passo, salvo.dados)


@pytest.mark.asyncio
async def test_confirmacao_mostra_peso_das_tarefas() -> None:
    """A confirmação deve mostrar o rótulo do peso (leve/média/crítica) para cada tarefa."""
    fluxo, _, _ = _fluxo()

    acoes, _ = await _confirmacao(fluxo, _tarefas_duas())
    pergunta = _perguntas(acoes)[0]
    resumo = pergunta.variaveis["resumo"]

    # Verifica que o resumo contém os rótulos de peso
    assert "(média)" in resumo  # peso 3
    assert "(leve)" in resumo  # peso 1
    # Verifica a ordem e estrutura
    assert "1. Ligar para o dentista" in resumo
    assert "2. Comprar pão" in resumo


@pytest.mark.asyncio
async def test_opcao_4_muda_peso_uma_tarefa_pula_para_escolha_peso() -> None:
    """Com uma só tarefa, opção 4 vai direto para escolher o novo peso."""
    fluxo, _, repo = _fluxo(_tarefa_uma())
    _, estado = await _confirmacao(fluxo, _tarefa_uma())

    # Escolhe opção 4 (Mudar peso)
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado, _contexto()))

    # Deve perguntar o novo peso
    perguntas = _perguntas(acoes)
    assert len(perguntas) == 1
    assert perguntas[0].chave == "captura.peso.pergunta_novo_peso"
    assert "Ligar para o dentista" in perguntas[0].variaveis["tarefa"]
    assert perguntas[0].opcoes == (
        "captura.peso.opcao_leve",
        "captura.peso.opcao_media",
        "captura.peso.opcao_critica",
    )
    assert _salvo(acoes).passo == "mudar_peso_valor"
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_opcao_4_muda_peso_multiplas_tarefas_pergunta_qual_tarefa() -> None:
    """Com múltiplas tarefas, opção 4 envia texto com lista numerada das tarefas."""
    fluxo, _, repo = _fluxo(_tarefas_duas())
    _, estado = await _confirmacao(fluxo, _tarefas_duas())

    # Escolhe opção 4 (Mudar peso)
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado, _contexto()))

    # Deve enviar texto com a lista das tarefas
    textos = _textos(acoes)
    assert len(textos) == 1
    assert textos[0].chave == "captura.peso.pergunta_tarefa"
    assert "Ligar para o dentista" in textos[0].variaveis["resumo"]
    assert "Comprar pão" in textos[0].variaveis["resumo"]
    assert "(média)" in textos[0].variaveis["resumo"]
    assert "(leve)" in textos[0].variaveis["resumo"]
    assert _salvo(acoes).passo == "mudar_peso_tarefa"
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_mudar_peso_tarefa_invalida_repete_pergunta() -> None:
    """Número de tarefa inválido repete a lista sem salvar."""
    fluxo, _, repo = _fluxo(_tarefas_duas())
    _, estado = await _confirmacao(fluxo, _tarefas_duas())

    # Opção 4
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado, _contexto()))
    estado_tarefa = _estado(_salvo(acoes).passo, _salvo(acoes).dados)

    # Resposta inválida (número fora do intervalo)
    acoes = _acoes(await fluxo.tratar(_msg("5"), estado_tarefa, _contexto()))

    # Deve repetir a lista das tarefas (EnviarTexto)
    textos = _textos(acoes)
    assert len(textos) == 1
    assert textos[0].chave == "captura.peso.pergunta_tarefa"
    assert _salvo(acoes).passo == "mudar_peso_tarefa"
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_mudar_peso_valor_invalido_repete_pergunta() -> None:
    """Opção de peso inválida repete a pergunta sem salvar."""
    fluxo, _, repo = _fluxo(_tarefa_uma())
    _, estado = await _confirmacao(fluxo, _tarefa_uma())

    # Opção 4 -> muda peso
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado, _contexto()))
    estado_peso = _estado(_salvo(acoes).passo, _salvo(acoes).dados)

    # Resposta inválida (não é 1, 2 ou 3)
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado_peso, _contexto()))

    # Deve repetir a pergunta do peso
    perguntas = _perguntas(acoes)
    assert len(perguntas) == 1
    assert perguntas[0].chave == "captura.peso.pergunta_novo_peso"
    assert _salvo(acoes).passo == "mudar_peso_valor"
    assert repo.criadas == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("escolha_peso", "peso_esperado", "peso_label"),
    [
        ("1", 1, "leve"),
        ("2", 3, "média"),
        ("3", 5, "crítica"),
    ],
)
async def test_mudar_peso_salva_com_novo_peso_e_volta_confirmacao(
    escolha_peso: str, peso_esperado: int, peso_label: str
) -> None:
    """Escolher peso válido atualiza a tarefa e volta à confirmação com o novo peso."""
    fluxo, _, repo = _fluxo(_tarefa_uma())
    _, estado = await _confirmacao(fluxo, _tarefa_uma())

    # Opção 4 -> muda peso
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado, _contexto()))
    estado_peso = _estado(_salvo(acoes).passo, _salvo(acoes).dados)

    # Escolhe o novo peso
    acoes = _acoes(await fluxo.tratar(_msg(escolha_peso), estado_peso, _contexto()))

    # Deve mostrar confirmação do peso alterado e voltar à confirmação
    assert _chaves(acoes)[0] == "captura.peso.confirmado"
    assert peso_label in _chaves(acoes)[0] or peso_label in str(acoes[0])

    # Verifica que voltou para confirmação
    salvo = _salvo(acoes)
    assert salvo.passo == "confirmacao"

    # Confirma salvando (opção 1)
    estado_confirmacao = _estado(salvo.passo, salvo.dados)
    acoes = _acoes(await fluxo.tratar(_msg("1"), estado_confirmacao, _contexto()))

    # Verifica que a tarefa foi salva com o novo peso
    assert len(repo.criadas) == 1
    _, novas, _ = repo.criadas[0]
    assert novas[0].peso == peso_esperado
    assert novas[0].texto == "Ligar para o dentista"


@pytest.mark.asyncio
async def test_mudar_peso_multiplas_tarefas_fluxo_completo() -> None:
    """Fluxo completo: escolhe tarefa 2, muda para crítica, volta e salva."""
    fluxo, _, repo = _fluxo(_tarefas_duas())
    _, estado = await _confirmacao(fluxo, _tarefas_duas())

    # Opção 4 (Mudar peso)
    acoes = _acoes(await fluxo.tratar(_msg("4"), estado, _contexto()))
    estado_tarefa = _estado(_salvo(acoes).passo, _salvo(acoes).dados)

    # Escolhe tarefa 2 (Comprar pão)
    acoes = _acoes(await fluxo.tratar(_msg("2"), estado_tarefa, _contexto()))
    estado_peso = _estado(_salvo(acoes).passo, _salvo(acoes).dados)

    # Escolhe peso crítica (3)
    acoes = _acoes(await fluxo.tratar(_msg("3"), estado_peso, _contexto()))

    # Volta para confirmação
    salvo = _salvo(acoes)
    assert salvo.passo == "confirmacao"

    # Confirma salvando
    estado_confirmacao = _estado(salvo.passo, salvo.dados)
    acoes = _acoes(await fluxo.tratar(_msg("1"), estado_confirmacao, _contexto()))

    # Verifica que ambas as tarefas foram salvas com pesos corretos
    assert len(repo.criadas) == 1
    _, novas, _ = repo.criadas[0]
    assert [(n.texto, n.peso) for n in novas] == [
        ("Ligar para o dentista", 3),  # manteve média
        ("Comprar pão", 5),  # mudou para crítica
    ]


@pytest.mark.asyncio
async def test_texto_confirmacao_peso_mostra_label_correto() -> None:
    """O texto de confirmação do peso mostra o label correto (leve/média/crítica)."""
    textos = Textos.carregar()

    for _escolha, label in [("1", "leve"), ("2", "média"), ("3", "crítica")]:
        resultado = textos.renderizar(
            "captura.peso.confirmado",
            {"tarefa": "Teste", "peso_label": label},
        )
        assert isinstance(resultado, Ok)
        assert label in resultado.valor
        assert "Teste" in resultado.valor


@pytest.mark.asyncio
async def test_resumo_mostra_peso_correto_para_todos_pesos() -> None:
    """O resumo mostra o rótulo correto para leve (1), média (3) e crítica (5)."""
    tarefas = [
        TarefaExtraida(descricao="Leve", quando=None, peso=1),
        TarefaExtraida(descricao="Media", quando=None, peso=3),
        TarefaExtraida(descricao="Critica", quando=None, peso=5),
    ]
    fluxo, _, _ = _fluxo(tarefas)
    acoes, _ = await _confirmacao(fluxo, tarefas)
    resumo = _perguntas(acoes)[0].variaveis["resumo"]

    assert "(leve)" in resumo
    assert "(média)" in resumo
    assert "(crítica)" in resumo


def test_textos_peso_existem_e_nao_citam_saude_nem_tdah() -> None:
    """Textos do fluxo de peso existem e não mencionam saúde/TDAH."""
    textos = Textos.carregar()
    chaves = sorted(c for c in textos.chaves() if c.startswith("captura.peso."))
    assert chaves == [
        "captura.peso.confirmado",
        "captura.peso.opcao_critica",
        "captura.peso.opcao_leve",
        "captura.peso.opcao_media",
        "captura.peso.pergunta_novo_peso",
        "captura.peso.pergunta_tarefa",
    ]
    for chave in chaves:
        # Renderiza com variáveis dummy
        vars_dummy = {"tarefa": "Teste", "peso_label": "leve", "resumo": "1. Teste"}
        if "pergunta_novo_peso" in chave:
            vars_dummy = {"tarefa": "Teste"}
        elif "opcao_" in chave:
            vars_dummy = {}
        resultado = textos.renderizar(chave, vars_dummy)
        assert isinstance(resultado, Ok)
        for palavra in ("saúde", "TDAH", "diagnóstico", "remédio", "humor"):
            assert palavra.lower() not in resultado.valor.lower()
