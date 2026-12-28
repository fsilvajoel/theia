"""API /admin/ia: autenticação, cadeia (GET/PUT) e estado."""

import json
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from tests.fakes.fake_fila import FakeFila
from tests.fakes.fake_mensagens import FakeMensagensRecebidas

from tehia.adaptadores.configuracao.armazenamento import ValorConfiguracao
from tehia.adaptadores.openrouter.estado import EstadoModelo
from tehia.apps.api.composicao import criar_app
from tehia.apps.api.rotas.admin_ia import AdminIA
from tehia.settings import Settings

TOKEN = "token-admin-super-secreto"  # noqa: S105
AGORA = datetime(2027, 1, 2, 3, 4, tzinfo=UTC)


class _Config:
    def __init__(self) -> None:
        self.dados: dict[str, str] = {}
        self.escritas = 0

    def ler(self, chave: str) -> ValorConfiguracao | None:
        valor = self.dados.get(chave)
        return None if valor is None else ValorConfiguracao(valor, AGORA)

    def gravar(self, chave: str, valor: str, *, autor: str = "") -> ValorConfiguracao:
        self.escritas += 1
        self.dados[chave] = valor
        return ValorConfiguracao(valor, AGORA)


class _Estado:
    def registrar_sucesso(self, modelo: str, em: datetime) -> None: ...

    def registrar_erro(self, modelo: str, codigo: str, em: datetime) -> None: ...

    def listar(self) -> list[EstadoModelo]:
        return [
            EstadoModelo("a/um", None, "http_402", AGORA),
            EstadoModelo("b/dois", AGORA, None, None),
        ]


def _cliente(
    monkeypatch: pytest.MonkeyPatch,
    *,
    token: str | None = TOKEN,
    catalogo: set[str] | None = None,
) -> tuple[TestClient, _Config]:
    for nome in ("DATABASE_URL", "EVOLUTION_API_KEY", "WEBHOOK_APIKEY", "CHAVE_MESTRA"):
        monkeypatch.setenv(nome, "x")
    if token is None:
        monkeypatch.delenv("ADMIN_API_TOKEN", raising=False)
    else:
        monkeypatch.setenv("ADMIN_API_TOKEN", token)
    config = _Config()
    admin = AdminIA(config, _Estado(), lambda: catalogo)
    app = criar_app(Settings(), FakeFila(), FakeMensagensRecebidas(), admin_ia=admin)
    return TestClient(app), config


AUTH = {"Authorization": f"Bearer {TOKEN}"}
ROTAS = [("GET", "/admin/ia/cadeia"), ("PUT", "/admin/ia/cadeia"), ("GET", "/admin/ia/estado")]


@pytest.mark.parametrize(("metodo", "caminho"), ROTAS)
def test_sem_token_configurado_rotas_nao_existem(
    monkeypatch: pytest.MonkeyPatch, metodo: str, caminho: str
) -> None:
    cliente, _ = _cliente(monkeypatch, token=None)
    assert (
        cliente.request(metodo, caminho, headers=AUTH, json={"modelos": ["a/b"]}).status_code == 404
    )


@pytest.mark.parametrize(("metodo", "caminho"), ROTAS)
def test_sem_cabecalho_401_e_token_errado_403(
    monkeypatch: pytest.MonkeyPatch, metodo: str, caminho: str
) -> None:
    cliente, config = _cliente(monkeypatch)
    corpo = {"modelos": ["a/b"]}
    assert cliente.request(metodo, caminho, json=corpo).status_code == 401
    errado = cliente.request(metodo, caminho, json=corpo, headers={"Authorization": "Bearer x"})
    assert errado.status_code == 403
    assert TOKEN not in errado.text
    assert config.escritas == 0


def test_get_cadeia_padrao_e_depois_do_banco(monkeypatch: pytest.MonkeyPatch) -> None:
    cliente, config = _cliente(monkeypatch)
    padrao = cliente.get("/admin/ia/cadeia", headers=AUTH).json()
    assert padrao["origem"] == "padrao"
    assert padrao["modelos"][0] == "deepseek/deepseek-v4.1-flash"
    config.dados["ia.cadeia_modelos"] = json.dumps(["x/y"])
    banco = cliente.get("/admin/ia/cadeia", headers=AUTH).json()
    assert banco["origem"] == "banco"
    assert banco["modelos"] == ["x/y"]
    assert banco["atualizado_em"] is not None


def test_put_grava_e_devolve_cadeia_efetiva(monkeypatch: pytest.MonkeyPatch) -> None:
    cliente, config = _cliente(monkeypatch, catalogo={"x/y", "z/w"})
    resposta = cliente.put("/admin/ia/cadeia", headers=AUTH, json={"modelos": ["x/y", "z/w"]})
    assert resposta.status_code == 200
    assert resposta.json()["modelos"] == ["x/y", "z/w"]
    assert resposta.json()["avisos"] == []
    assert json.loads(config.dados["ia.cadeia_modelos"]) == ["x/y", "z/w"]


@pytest.mark.parametrize(
    "modelos",
    [["semBarra"], ["a/b", "A/B"], [f"a/m{i}" for i in range(6)], []],
)
def test_put_invalido_422_e_nada_gravado(
    monkeypatch: pytest.MonkeyPatch, modelos: list[str]
) -> None:
    cliente, config = _cliente(monkeypatch)
    assert (
        cliente.put("/admin/ia/cadeia", headers=AUTH, json={"modelos": modelos}).status_code == 422
    )
    assert config.escritas == 0


@pytest.mark.parametrize("catalogo", [None, {"outro/modelo"}])
def test_modelo_fora_da_lista_publica_so_avisa(
    monkeypatch: pytest.MonkeyPatch, catalogo: set[str] | None
) -> None:
    cliente, config = _cliente(monkeypatch, catalogo=catalogo)
    resposta = cliente.put("/admin/ia/cadeia", headers=AUTH, json={"modelos": ["x/y"]})
    assert resposta.status_code == 200
    assert len(resposta.json()["avisos"]) == 1
    assert config.escritas == 1


def test_estado_por_modelo(monkeypatch: pytest.MonkeyPatch) -> None:
    cliente, _ = _cliente(monkeypatch)
    dados = cliente.get("/admin/ia/estado", headers=AUTH).json()
    assert [d["modelo"] for d in dados] == ["a/um", "b/dois"]
    assert dados[0]["ultimo_erro_codigo"] == "http_402"
    assert dados[1]["ultimo_sucesso_em"] is not None
