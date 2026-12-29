from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

from structlog.testing import capture_logs
from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio

from tehia.apps.worker.composicao import IAIndisponivel
from tehia.modulos.captura.casos_de_uso.extrair_tarefas import (
    CHAVE_LIMITE_DIARIO,
    LIMITE_PADRAO,
    ExtrairTarefas,
)
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.ia import CODIGO_IA_INDISPONIVEL, ErroIA, IAPort
from tehia.shared.resultado import Err, Ok, Resultado

FUSO = timezone(timedelta(hours=-3))
AGORA = datetime(2026, 12, 11, 10, 0, tzinfo=FUSO)
USUARIO = UsuarioId(uuid4())
VALIDO: dict[str, object] = {
    "tarefas": [{"descricao": "ligar para o dentista", "quando": None, "peso": 1}]
}
INVALIDO: dict[str, object] = {"tarefas": "nao e lista"}


@dataclass
class FakeIA(IAPort):
    respostas: list[Resultado[dict[str, object], ErroIA]]
    prompts: list[str] = field(default_factory=list)

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        self.prompts.append(prompt)
        return self.respostas[min(len(self.prompts), len(self.respostas)) - 1]

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        return Ok(intencoes[0])


def montar(
    respostas: list[Resultado[dict[str, object], ErroIA]],
    config: dict[str, str] | None = None,
    relogio: Callable[[], FakeRelogio] = lambda: FakeRelogio(AGORA),
) -> tuple[ExtrairTarefas, FakeIA, FakeEventos]:
    ia = FakeIA(respostas)
    eventos = FakeEventos()
    caso = ExtrairTarefas(ia, FakeConfiguracao(config or {}), eventos, relogio())
    return caso, ia, eventos


async def test_extrai_tarefas_validas() -> None:
    caso, ia, eventos = montar([Ok(VALIDO)])
    r = await caso.executar(USUARIO, "amanha ligar para o dentista")
    assert isinstance(r, Ok)
    assert [t.descricao for t in r.valor] == ["Ligar para o dentista"]
    assert len(ia.prompts) == 1
    assert len(eventos.registrados) == 1


async def test_pseudonimiza_antes_de_enviar() -> None:
    caso, ia, _ = montar([Ok(VALIDO)])
    await caso.executar(USUARIO, "ligar 11 98765-4321 e joel@exemplo.com")
    assert "98765" not in ia.prompts[0]
    assert "joel@exemplo.com" not in ia.prompts[0]
    assert "[TELEFONE]" in ia.prompts[0]


async def test_json_invalido_tenta_uma_vez_e_recupera() -> None:
    caso, ia, _ = montar([Ok(INVALIDO), Ok(VALIDO)])
    r = await caso.executar(USUARIO, "x")
    assert isinstance(r, Ok)
    assert len(ia.prompts) == 2


async def test_lista_vazia_valida_e_ok_sem_retentar() -> None:
    caso, ia, _ = montar([Ok({"tarefas": []})])
    r = await caso.executar(USUARIO, "oi")
    assert isinstance(r, Ok)
    assert r.valor == []
    assert len(ia.prompts) == 1


async def test_json_invalido_duas_vezes_e_err() -> None:
    caso, ia, _ = montar([Ok(INVALIDO), Ok(INVALIDO)])
    r = await caso.executar(USUARIO, "x")
    assert isinstance(r, Err)
    assert len(ia.prompts) == 2


async def test_erro_da_ia_e_err_sem_nova_tentativa() -> None:
    caso, ia, _ = montar([Err(ErroIA("ia.falha", "falhou"))])
    r = await caso.executar(USUARIO, "x")
    assert isinstance(r, Err)
    assert len(ia.prompts) == 1


async def test_limite_padrao_e_20() -> None:
    assert LIMITE_PADRAO == 20
    caso, ia, _ = montar([Ok(VALIDO)])
    for _ in range(LIMITE_PADRAO):
        assert isinstance(await caso.executar(USUARIO, "x"), Ok)
    r = await caso.executar(USUARIO, "x")
    assert isinstance(r, Err)
    assert r.erro.codigo == "captura.limite_diario"
    assert len(ia.prompts) == LIMITE_PADRAO


async def test_limite_configuravel_e_por_pessoa() -> None:
    caso, _, _ = montar([Ok(VALIDO)], {CHAVE_LIMITE_DIARIO: "1"})
    assert isinstance(await caso.executar(USUARIO, "x"), Ok)
    assert isinstance(await caso.executar(USUARIO, "x"), Err)
    assert isinstance(await caso.executar(UsuarioId(uuid4()), "x"), Ok)


async def test_limite_invalido_na_config_usa_padrao() -> None:
    caso, _, _ = montar([Ok(VALIDO)], {CHAVE_LIMITE_DIARIO: "abc"})
    for _ in range(LIMITE_PADRAO):
        assert isinstance(await caso.executar(USUARIO, "x"), Ok)
    assert isinstance(await caso.executar(USUARIO, "x"), Err)


async def test_limite_zera_no_dia_seguinte() -> None:
    relogio = FakeRelogio(AGORA)
    caso = ExtrairTarefas(
        FakeIA([Ok(VALIDO)]), FakeConfiguracao({CHAVE_LIMITE_DIARIO: "1"}), FakeEventos(), relogio
    )
    assert isinstance(await caso.executar(USUARIO, "x"), Ok)
    assert isinstance(await caso.executar(USUARIO, "x"), Err)
    relogio._agora = AGORA + timedelta(days=1)
    assert isinstance(await caso.executar(USUARIO, "x"), Ok)


async def test_evento_de_custo_sem_texto_do_usuario() -> None:
    caso, _, eventos = montar([Ok(INVALIDO), Ok(VALIDO)])
    await caso.executar(USUARIO, "segredo-do-usuario 98765-4321")
    assert len(eventos.registrados) == 1
    ev = eventos.registrados[0]
    assert ev.usuario_id == USUARIO
    assert ev.dados["tentativas"] == 2
    assert "segredo" not in repr(ev)


async def test_sem_ia_configurada_nao_grava_ia_chamada_nem_consome_o_limite() -> None:
    indisponivel: Resultado[dict[str, object], ErroIA] = Err(
        ErroIA(codigo=CODIGO_IA_INDISPONIVEL, mensagem="IA não configurada.")
    )
    caso, ia, eventos = montar(
        [indisponivel, indisponivel, Ok(VALIDO)], config={CHAVE_LIMITE_DIARIO: "1"}
    )

    for _ in range(2):
        r = await caso.executar(USUARIO, "ligar para o dentista")
        assert isinstance(r, Err)
        assert r.erro.codigo == "captura.ia_indisponivel"
    assert eventos.registrados == []

    # O limite de 1 ainda está livre: a primeira chamada de verdade passa.
    assert isinstance(await caso.executar(USUARIO, "ligar para o dentista"), Ok)
    assert [e.tipo for e in eventos.registrados] == ["captura.ia_chamada"]


async def test_ia_indisponivel_da_composicao_usa_o_codigo_da_porta() -> None:
    r = IAIndisponivel().completar("x", {})
    assert isinstance(r, Err)
    assert r.erro.codigo == CODIGO_IA_INDISPONIVEL


PENDENTES = (
    TarefaExtraida("Ir ao dentista", datetime(2026, 12, 15, 12, 0, tzinfo=UTC), 3),
    TarefaExtraida("Comprar pão"),
)


async def test_com_pendentes_usa_o_prompt_de_revisao_e_registra_rev_v1() -> None:
    caso, ia, eventos = montar([Ok(VALIDO)])
    r = await caso.executar(USUARIO, "dentista às 10:30", pendentes=PENDENTES)
    assert isinstance(r, Ok)
    assert ia.prompts[0].startswith("[revisar_tarefas rev-v1]")
    assert "Ir ao dentista" in ia.prompts[0]
    assert "dentista às 10:30" in ia.prompts[0]
    assert eventos.registrados[0].dados["prompt"] == "rev-v1"


async def test_sem_pendentes_registra_v2() -> None:
    caso, ia, eventos = montar([Ok(VALIDO)])
    await caso.executar(USUARIO, "x")
    assert ia.prompts[0].startswith("[extrair_tarefas v2]")
    assert eventos.registrados[0].dados["prompt"] == "v2"


async def test_limite_na_revisao_registra_rev_v1() -> None:
    caso, ia, eventos = montar([Ok(VALIDO)], {CHAVE_LIMITE_DIARIO: "0"})
    r = await caso.executar(USUARIO, "x", pendentes=PENDENTES)
    assert isinstance(r, Err)
    assert r.erro.codigo == "captura.limite_diario"
    assert ia.prompts == []
    assert eventos.registrados[0].dados["prompt"] == "rev-v1"


PARCIAL: dict[str, object] = {
    "tarefas": [
        {"descricao": "Ir ao dentista", "quando": "amanhã", "peso": 3},
        {"descricao": "Comprar pão", "quando": None, "peso": 1},
    ]
}


async def test_revisao_com_item_invalido_nao_perde_item_em_silencio() -> None:
    caso, ia, _ = montar([Ok(PARCIAL), Ok(PARCIAL)])
    r = await caso.executar(USUARIO, "dentista às 10:30", pendentes=PENDENTES)
    assert isinstance(r, Err)
    assert r.erro.codigo == "captura.extracao_invalida"
    assert len(ia.prompts) == 2


async def test_captura_nova_continua_aceitando_os_itens_validos() -> None:
    caso, ia, _ = montar([Ok(PARCIAL)])
    r = await caso.executar(USUARIO, "x")
    assert isinstance(r, Ok)
    assert [t.descricao for t in r.valor] == ["Comprar pão"]
    assert len(ia.prompts) == 1


async def test_tarefas_fora_do_formato_sao_registradas_a_cada_tentativa_sem_texto() -> None:
    malformed: dict[str, object] = {"tarefas": "conteudo-privado-do-modelo"}
    caso, _, _ = montar([Ok(malformed), Ok(malformed)])
    with capture_logs() as logs:
        await caso.executar(USUARIO, "texto-privado-da-pessoa")

    recorded = [e for e in logs if e["event"] == "ia.fora_formato"]
    assert [(e["codigo"], e["tentativa"]) for e in recorded] == [
        ("tarefas_invalidas", 1),
        ("tarefas_invalidas", 2),
    ]
    values = " ".join(str(v) for e in logs for v in e.values())
    assert "privado" not in values


async def test_tarefas_validas_nao_registram_fora_do_formato() -> None:
    caso, _, _ = montar([Ok(VALIDO)])
    with capture_logs() as logs:
        await caso.executar(USUARIO, "x")

    assert not any(e["event"] == "ia.fora_formato" for e in logs)
