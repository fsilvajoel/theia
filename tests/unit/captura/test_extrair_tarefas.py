from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from tests.fakes.eventos import FakeEventos
from tests.fakes.fake_configuracao import FakeConfiguracao
from tests.fakes.fake_relogio import FakeRelogio

from tehia.modulos.captura.casos_de_uso.extrair_tarefas import (
    CHAVE_LIMITE_DIARIO,
    LIMITE_PADRAO,
    ExtrairTarefas,
)
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.ia import ErroIA, IAPort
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
    assert [t.descricao for t in r.valor] == ["ligar para o dentista"]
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
