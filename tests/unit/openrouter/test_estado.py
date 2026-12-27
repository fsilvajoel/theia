from datetime import UTC, datetime

from tehia.adaptadores.openrouter.estado import (
    EstadoModelo,
    RegistroEstadoModelos,
)


class _Arm:
    def __init__(self) -> None:
        self.chamadas: list[tuple[str, str, str | None]] = []
        self.falha = False

    def registrar_sucesso(self, modelo: str, em: datetime) -> None:
        if self.falha:
            raise RuntimeError("x")
        self.chamadas.append(("ok", modelo, None))

    def registrar_erro(self, modelo: str, codigo: str, em: datetime) -> None:
        self.chamadas.append(("erro", modelo, codigo))

    def listar(self) -> list[EstadoModelo]:
        return []


class _Rel:
    t = 0.0

    def __call__(self) -> float:
        return self.t


def _reg() -> tuple[RegistroEstadoModelos, _Arm, _Rel]:
    arm, rel = _Arm(), _Rel()
    return (
        RegistroEstadoModelos(arm, relogio=rel, agora=lambda: datetime(2027, 1, 1, tzinfo=UTC)),
        arm,
        rel,
    )


def test_uma_escrita_por_modelo_a_cada_30s() -> None:
    reg, arm, rel = _reg()
    reg.sucesso("a/b")
    reg.sucesso("a/b")
    reg.sucesso("c/d")
    assert arm.chamadas == [("ok", "a/b", None), ("ok", "c/d", None)]
    rel.t = 31
    reg.sucesso("a/b")
    assert len(arm.chamadas) == 3


def test_erro_com_codigo_novo_passa_mesmo_dentro_da_janela() -> None:
    reg, arm, _ = _reg()
    reg.erro("a/b", "http_402")
    reg.erro("a/b", "http_402")
    reg.erro("a/b", "http_404")
    assert arm.chamadas == [("erro", "a/b", "http_402"), ("erro", "a/b", "http_404")]


def test_falha_ao_gravar_nao_propaga() -> None:
    reg, arm, _ = _reg()
    arm.falha = True
    reg.sucesso("a/b")
