from tehia.shared.portas.canal import (
    Ignorada,
)
from tehia.shared.resultado import Ok
from tests.fakes.fake_canal import FakeCanal


async def test_fake_canal_enviar_texto_registra() -> None:
    canal = FakeCanal()
    resultado = await canal.enviar_texto("+5511999999999", "oi")
    assert isinstance(resultado, Ok)
    recibo = resultado.valor
    assert recibo.destino == "+5511999999999"
    assert canal.mensagens_enviadas == [("+5511999999999", "oi")]


async def test_fake_canal_perguntar_registra() -> None:
    canal = FakeCanal()
    resultado = await canal.perguntar(
        "+5511999999999", "pergunta-1", "Qual opcao?", ("a", "b", "c")
    )
    assert isinstance(resultado, Ok)
    recibo = resultado.valor
    assert recibo.destino == "+5511999999999"
    assert canal.perguntas_feitas == [
        ("+5511999999999", "pergunta-1", "Qual opcao?", ("a", "b", "c"))
    ]


def test_fake_canal_normalizar_retorna_configurado() -> None:
    canal = FakeCanal()
    canal.normalizar_retorno = Ignorada(motivo="sem interesse")
    resultado = canal.normalizar({})
    assert isinstance(resultado, Ignorada)
    assert resultado.motivo == "sem interesse"
