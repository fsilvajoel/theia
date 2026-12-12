import pytest
from tests.fakes.fake_canal import FakeCanal

from tehia.apps.worker.processador import ProcessadorEco
from tehia.shared.portas.canal import MensagemRecebida

REMETENTE = "remetente-teste@s.whatsapp.net"


@pytest.mark.parametrize(
    ("eco_ativo", "remetente", "texto", "encaminhada", "destino_teste"),
    [
        (False, REMETENTE, "teste-wa-abc123", False, REMETENTE),
        (True, "outro-teste@s.whatsapp.net", "teste-wa-abc123", False, REMETENTE),
        (True, REMETENTE, "texto livre", False, REMETENTE),
        (True, "grupo-teste@g.us", "teste-wa-abc123", False, "grupo-teste@g.us"),
        (True, REMETENTE, "teste-wa-abc123", True, REMETENTE),
    ],
)
async def test_eco_nao_responde_fora_do_remetente_e_texto_de_teste(
    eco_ativo: bool,
    remetente: str,
    texto: str,
    encaminhada: bool,
    destino_teste: str,
) -> None:
    mensagem = MensagemRecebida(
        canal="evolution",
        id_externo="evento-1",
        remetente=remetente,
        tipo="texto",
        texto=texto,
        encaminhada=encaminhada,
        recebida_em="2026-12-11T19:00:00Z",
    )
    canal = FakeCanal()
    processador = ProcessadorEco(
        canal=canal,
        eco_ativo=eco_ativo,
        destino_teste=destino_teste,
    )

    await processador.executar(mensagem)

    assert canal.mensagens_enviadas == []
