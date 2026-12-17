from datetime import UTC, datetime
from uuid import uuid4

import pytest
from tests.fakes.bateria import FakeBateria
from tests.fakes.fake_canal import FakeCanal
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.perguntas import FakePerguntas

from tehia.apps.worker.bateria import PerguntaBateria
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.modulos.pontuacao.casos_de_uso.bateria import BateriaCasoDeUso
from tehia.modulos.pontuacao.dominio.bateria import ConsentimentoBateria
from tehia.shared.ids import UsuarioId

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
FUSO = "America/Sao_Paulo"
ATIVA = {"bateria_ativa": "true", "bateria_encerramento": "2027-03-01"}


async def _perguntar(
    config: dict[str, str], consentimento: ConsentimentoBateria
) -> tuple[FakeCanal, FakePerguntas, UsuarioId]:
    usuario = UsuarioId(uuid4())
    repositorio = FakeBateria()
    repositorio.consentimentos[usuario] = consentimento
    canal, perguntas = FakeCanal(), FakePerguntas()
    servico = PerguntaBateria(
        BateriaCasoDeUso(repositorio, repositorio.dias),
        perguntas,
        canal,
        Textos.carregar(),
        FakeConfiguracao(config),
    )
    await servico.perguntar(usuario, "destino", FUSO, AGORA)
    return canal, perguntas, usuario


async def test_com_consentimento_pergunta_com_pular() -> None:
    canal, perguntas, usuario = await _perguntar(ATIVA, ConsentimentoBateria.ACEITO)
    [(_, _, _, opcoes)] = canal.perguntas_feitas
    assert opcoes == ("Baixa", "Média", "Cheia", "Pular")
    aberta = await perguntas.aberta_mais_recente(usuario, AGORA)
    assert aberta is not None
    assert aberta.fluxo == "bateria"


@pytest.mark.parametrize(
    ("config", "consentimento"),
    [({}, ConsentimentoBateria.ACEITO), (ATIVA, ConsentimentoBateria.RETIRADO)],
)
async def test_flag_desligada_ou_sem_consentimento_nao_envia(
    config: dict[str, str], consentimento: ConsentimentoBateria
) -> None:
    canal, _, _ = await _perguntar(config, consentimento)
    assert canal.perguntas_feitas == []
