"""Testes para a funcionalidade de mudança de peso na captura de tarefas."""

from typing import Literal

import pytest
from tests.fakes.captura import FakeExtrator, FakeRepositorioTarefas
from tests.unit.captura.support import (
    AGORA,
    AMANHA,
    actions_of,
    build_context,
    build_state,
    saved_state,
    sent_keys,
    two_tasks,
)

from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.modulos.captura.fluxos.captura import FluxoCaptura
from tehia.shared.conversa.acoes import (
    Acao,
    EnviarTexto,
    Perguntar,
)
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado


def _tarefa_uma() -> list[TarefaExtraida]:
    return [TarefaExtraida(descricao="Ligar para o dentista", quando=AMANHA, peso=3)]


def _fluxo(
    tarefas: list[TarefaExtraida] | None = None, erro: bool = False
) -> tuple[FluxoCaptura, FakeExtrator, FakeRepositorioTarefas]:
    resultado: Resultado[list[TarefaExtraida], Erro] = (
        Err(Erro("captura.ia_falhou", "falhou"))
        if erro
        else Ok(tarefas if tarefas is not None else two_tasks())
    )
    extrator = FakeExtrator(resultado)
    repo = FakeRepositorioTarefas()
    return FluxoCaptura(extrator, repo), extrator, repo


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


def _textos(lista: list[Acao]) -> list[EnviarTexto]:
    return [a for a in lista if isinstance(a, EnviarTexto)]


def _perguntas(lista: list[Acao]) -> list[Perguntar]:
    return [a for a in lista if isinstance(a, Perguntar)]


async def _confirmacao(
    fluxo: FluxoCaptura, tarefas: list[TarefaExtraida] | None = None
) -> tuple[list[Acao], EstadoConversa]:
    acoes = actions_of(await fluxo.iniciar(_msg("texto qualquer"), build_context()))
    salvo = saved_state(acoes)
    return acoes, build_state(salvo.passo, salvo.dados)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("descricao", "peso", "label"),
    [
        ("Ligar para o dentista", 3, "média"),
        ("Comprar pão", 1, "leve"),
        ("Tarefa crítica", 5, "crítica"),
    ],
)
async def test_confirmacao_mostra_peso_das_tarefas(
    descricao: str, peso: Literal[1, 3, 5], label: str
) -> None:
    """A confirmação deve mostrar o rótulo do peso (leve/média/crítica) para cada tarefa."""
    tarefas = [TarefaExtraida(descricao=descricao, quando=None, peso=peso)]
    fluxo, _, _ = _fluxo(tarefas)
    acoes, _ = await _confirmacao(fluxo, tarefas)
    resumo = _perguntas(acoes)[0].variaveis["resumo"]
    assert f"({label})" in resumo
    assert f"1. {descricao}" in resumo


@pytest.mark.asyncio
async def test_opcao_4_muda_peso_uma_tarefa_pula_para_escolha_peso() -> None:
    """Com uma só tarefa, opção 4 vai direto para escolher o novo peso."""
    fluxo, _, repo = _fluxo(_tarefa_uma())
    _, estado = await _confirmacao(fluxo, _tarefa_uma())

    # Escolhe opção 4 (Mudar peso)
    acoes = actions_of(await fluxo.tratar(_msg("4"), estado, build_context()))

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
    assert saved_state(acoes).passo == "mudar_peso_valor"
    assert repo.criadas == []


@pytest.mark.asyncio
async def test_opcao_4_muda_peso_multiplas_tarefas_pergunta_qual_tarefa() -> None:
    """Com múltiplas tarefas, opção 4 envia texto com lista numerada das tarefas."""
    fluxo, _, repo = _fluxo(two_tasks())
    _, estado = await _confirmacao(fluxo, two_tasks())

    # Escolhe opção 4 (Mudar peso)
    acoes = actions_of(await fluxo.tratar(_msg("4"), estado, build_context()))

    # Deve enviar texto com a lista das tarefas
    textos = _textos(acoes)
    assert len(textos) == 1
    assert textos[0].chave == "captura.peso.pergunta_tarefa"
    assert "Ligar para o dentista" in textos[0].variaveis["resumo"]
    assert "Comprar pão" in textos[0].variaveis["resumo"]
    assert "(média)" in textos[0].variaveis["resumo"]
    assert "(leve)" in textos[0].variaveis["resumo"]
    assert saved_state(acoes).passo == "mudar_peso_tarefa"
    assert repo.criadas == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("tarefas", "resposta", "passo", "pergunta"),
    [
        pytest.param(
            two_tasks(), "5", "mudar_peso_tarefa", "captura.peso.pergunta_tarefa", id="tarefa"
        ),
        pytest.param(
            _tarefa_uma(), "4", "mudar_peso_valor", "captura.peso.pergunta_novo_peso", id="valor"
        ),
    ],
)
async def test_mudar_peso_resposta_invalida_repete_pergunta(
    tarefas: list[TarefaExtraida], resposta: str, passo: str, pergunta: str
) -> None:
    """Número de tarefa ou de peso fora das opções repete a pergunta sem salvar."""
    fluxo, _, repo = _fluxo(tarefas)
    _, estado = await _confirmacao(fluxo, tarefas)

    # Opção 4 -> muda peso
    acoes = actions_of(await fluxo.tratar(_msg("4"), estado, build_context()))
    estado_peso = build_state(saved_state(acoes).passo, saved_state(acoes).dados)

    acoes = actions_of(await fluxo.tratar(_msg(resposta), estado_peso, build_context()))

    repetidas = [a.chave for a in acoes if isinstance(a, EnviarTexto | Perguntar)]
    assert repetidas == [pergunta]
    assert saved_state(acoes).passo == passo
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
    acoes = actions_of(await fluxo.tratar(_msg("4"), estado, build_context()))
    estado_peso = build_state(saved_state(acoes).passo, saved_state(acoes).dados)

    # Escolhe o novo peso
    acoes = actions_of(await fluxo.tratar(_msg(escolha_peso), estado_peso, build_context()))

    # Deve mostrar confirmação do peso alterado e voltar à confirmação
    assert sent_keys(acoes)[0] == "captura.peso.confirmado"
    assert peso_label in sent_keys(acoes)[0] or peso_label in str(acoes[0])

    # Verifica que voltou para confirmação
    salvo = saved_state(acoes)
    assert salvo.passo == "confirmacao"

    # Confirma salvando (opção 1)
    estado_confirmacao = build_state(salvo.passo, salvo.dados)
    acoes = actions_of(await fluxo.tratar(_msg("1"), estado_confirmacao, build_context()))

    # Verifica que a tarefa foi salva com o novo peso
    assert len(repo.criadas) == 1
    _, novas, _ = repo.criadas[0]
    assert novas[0].peso == peso_esperado
    assert novas[0].texto == "Ligar para o dentista"


@pytest.mark.asyncio
async def test_mudar_peso_multiplas_tarefas_fluxo_completo() -> None:
    """Fluxo completo: escolhe tarefa 2, muda para crítica, volta e salva."""
    fluxo, _, repo = _fluxo(two_tasks())
    _, estado = await _confirmacao(fluxo, two_tasks())

    # Opção 4 (Mudar peso)
    acoes = actions_of(await fluxo.tratar(_msg("4"), estado, build_context()))
    estado_tarefa = build_state(saved_state(acoes).passo, saved_state(acoes).dados)

    # Escolhe tarefa 2 (Comprar pão)
    acoes = actions_of(await fluxo.tratar(_msg("2"), estado_tarefa, build_context()))
    estado_peso = build_state(saved_state(acoes).passo, saved_state(acoes).dados)

    # Escolhe peso crítica (3)
    acoes = actions_of(await fluxo.tratar(_msg("3"), estado_peso, build_context()))

    # Volta para confirmação
    salvo = saved_state(acoes)
    assert salvo.passo == "confirmacao"

    # Confirma salvando
    estado_confirmacao = build_state(salvo.passo, salvo.dados)
    acoes = actions_of(await fluxo.tratar(_msg("1"), estado_confirmacao, build_context()))

    # Verifica que ambas as tarefas foram salvas com pesos corretos
    assert len(repo.criadas) == 1
    _, novas, _ = repo.criadas[0]
    assert [(n.texto, n.peso) for n in novas] == [
        ("Ligar para o dentista", 3),  # manteve média
        ("Comprar pão", 5),  # mudou para crítica
    ]


@pytest.mark.asyncio
async def test_frase_nova_no_passo_de_peso_vira_nova_captura() -> None:
    fluxo, extrator, repo = _fluxo(_tarefa_uma())
    _, estado = await _confirmacao(fluxo, _tarefa_uma())
    acoes = actions_of(await fluxo.tratar(_msg("4"), estado, build_context()))
    estado_peso = build_state(saved_state(acoes).passo, saved_state(acoes).dados)
    await fluxo.tratar(_msg("marcar dentista para sexta"), estado_peso, build_context())
    assert extrator.chamadas[-1][1] == "marcar dentista para sexta"
    assert repo.criadas == []
