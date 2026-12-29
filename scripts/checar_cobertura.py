"""Checa pisos de cobertura por camada a partir do coverage.json.

Modo aviso por padrão: imprime a tabela e sai com código 0, mesmo abaixo do piso.
Passe --erro para tratar piso não atingido como falha (código de saída 1).
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import TypedDict, cast

# Prefixo do caminho (relativo à raiz do projeto) -> piso mínimo de cobertura (%).
# "/infra/" não é prefixo: vale para qualquer arquivo com esse diretório no caminho
# e tem precedência sobre a camada que o contém.
# Valores de partida = baseline ~3 pp, a recalibrar após a limpeza de testes.
LIMITES: dict[str, int] = {
    "src/tehia/shared/": 90,
    "src/tehia/modulos/": 85,
    "src/tehia/apps/worker/": 80,
    "src/tehia/apps/api/": 75,
    "src/tehia/adaptadores/": 75,
    "/infra/": 70,
}

GLOBAL_MIN = 80


class TotaisCamada(TypedDict):
    linhas: int
    cobertas: int


def ler_json(caminho: str) -> dict[str, object]:
    """Lê o JSON de cobertura e retorna os dados brutos."""
    with open(caminho, encoding="utf-8") as arquivo:
        return cast("dict[str, object]", json.load(arquivo))


def prefixo_da_camada(caminho_arquivo: str) -> str | None:
    """Retorna o prefixo de camada do caminho do arquivo, ou None."""
    normalizado = caminho_arquivo.removeprefix("./").removeprefix("/")
    if "/infra/" in normalizado:
        return "/infra/"
    for prefixo in LIMITES:
        if normalizado.startswith(prefixo):
            return prefixo
    return None


def totais_por_camada(
    dados: dict[str, object],
) -> tuple[dict[str, TotaisCamada], int, int]:
    """Soma linhas totais e executadas por camada, além dos totais globais."""
    totais: dict[str, TotaisCamada] = {prefixo: {"linhas": 0, "cobertas": 0} for prefixo in LIMITES}
    linhas_globais = 0
    cobertas_globais = 0
    arquivos = dados.get("files", {})
    if not isinstance(arquivos, dict):
        return totais, linhas_globais, cobertas_globais
    for caminho, info in arquivos.items():
        if not isinstance(caminho, str) or not isinstance(info, dict):
            continue
        resumo = info.get("summary", {})
        if not isinstance(resumo, dict):
            continue
        statements = resumo.get("num_statements", 0)
        executadas = resumo.get("covered_lines", 0)
        if not isinstance(statements, int) or isinstance(statements, bool):
            statements = 0
        if not isinstance(executadas, int) or isinstance(executadas, bool):
            executadas = 0
        linhas_globais += statements
        cobertas_globais += executadas
        prefixo = prefixo_da_camada(caminho)
        if prefixo is None:
            continue
        totais[prefixo]["linhas"] += statements
        totais[prefixo]["cobertas"] += executadas
    return totais, linhas_globais, cobertas_globais


def percentual(cobertas: int, linhas: int) -> float:
    """Calcula o percentual de cobertura; zero se não houver linhas."""
    if linhas <= 0:
        return 0.0
    return cobertas / linhas * 100


def formatar_inteiro(valor: int) -> str:
    """Formata inteiro com separador de milhares no estilo pt-BR."""
    return f"{valor:,}".replace(",", ".")


def formatar_percentual(valor: float) -> str:
    """Formata percentual com vírgula decimal, pt-BR, uma casa decimal."""
    return f"{valor:.1f}%".replace(".", ",")


def status_da_camada(cobertas: int, linhas: int, minimo: int) -> str:
    """Retorna 'ok' se o percentual atingir o piso, caso contrário 'abaixo do piso'."""
    if percentual(cobertas, linhas) >= minimo:
        return "ok"
    return "abaixo do piso"


def construir_tabela(totais: dict[str, TotaisCamada]) -> list[str]:
    """Monta as linhas formatadas da tabela por camada."""
    linhas_tabela: list[str] = []
    for prefixo, minimo in LIMITES.items():
        camada = totais[prefixo]
        linhas = camada["linhas"]
        cobertas = camada["cobertas"]
        cobertura = percentual(cobertas, linhas)
        status = status_da_camada(cobertas, linhas, minimo)
        linhas_tabela.append(
            f"{prefixo:<30} {formatar_inteiro(linhas):>6} "
            f"{formatar_percentual(cobertura):>10} {minimo:>6}% {status}"
        )
    return linhas_tabela


def main() -> int:
    """Ponto de entrada: lê o JSON, imprime a tabela e define o código de saída."""
    parser = argparse.ArgumentParser(
        description="Checa pisos de cobertura por camada a partir do coverage.json.",
    )
    parser.add_argument(
        "arquivo",
        nargs="?",
        default="coverage.json",
        help="caminho do arquivo coverage.json (padrão: coverage.json)",
    )
    parser.add_argument(
        "--erro",
        action="store_true",
        help="sai com código 1 se algum piso não for atingido (padrão é modo aviso, código 0)",
    )
    args = parser.parse_args()

    try:
        dados = ler_json(args.arquivo)
    except OSError as erro:
        sys.stderr.write(f"erro: não foi possível ler '{args.arquivo}': {erro}\n")
        return 2

    totais, linhas_globais, cobertas_globais = totais_por_camada(dados)

    cabecalho = f"{'Camada':<30} {'Linhas':>6} {'Cobertura':>10} {'Mínimo':>6} {'Status'}"
    separador = "-" * len(cabecalho)
    sys.stdout.write(cabecalho + "\n")
    sys.stdout.write(separador + "\n")
    falhou = False
    for linha in construir_tabela(totais):
        if "abaixo do piso" in linha:
            falhou = True
        sys.stdout.write(linha + "\n")
    sys.stdout.write(separador + "\n")

    cobertura_global = percentual(cobertas_globais, linhas_globais)
    status_global = "ok" if cobertura_global >= GLOBAL_MIN else "abaixo do piso"
    if status_global != "ok":
        falhou = True
    linhas_globais_format = formatar_inteiro(linhas_globais)
    cobertura_global_format = formatar_percentual(cobertura_global)
    sys.stdout.write(
        f"{'GLOBAL':<30} {linhas_globais_format:>6} "
        f"{cobertura_global_format:>10} {GLOBAL_MIN:>6}% {status_global}\n"
    )

    if falhou and args.erro:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
