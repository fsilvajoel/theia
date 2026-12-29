"""O checador de pisos lê as chaves do coverage.json e separa as camadas."""

from scripts.checar_cobertura import totais_por_camada


def _arquivo(linhas: int, cobertas: int) -> dict[str, object]:
    return {"summary": {"num_statements": linhas, "covered_lines": cobertas}}


def test_soma_linhas_cobertas_e_infra_tem_precedencia() -> None:
    dados: dict[str, object] = {
        "files": {
            "src/tehia/modulos/salas/dominio/room.py": _arquivo(10, 9),
            "src/tehia/modulos/salas/infra/repositorio.py": _arquivo(20, 5),
            "src/tehia/settings.py": _arquivo(4, 4),
        }
    }

    camadas, linhas, cobertas = totais_por_camada(dados)

    assert camadas["src/tehia/modulos/"] == {"linhas": 10, "cobertas": 9}
    assert camadas["/infra/"] == {"linhas": 20, "cobertas": 5}
    assert (linhas, cobertas) == (34, 18)
