from pathlib import Path
from re import Pattern, compile

from tehia.modulos.conversa.textos import Textos

RAIZ: Path = Path(__file__).resolve().parents[4]
DIRETORIO_SRC: Path = RAIZ / "src"

PADRAO_CHAVE_TEXTO: Pattern[str] = compile(r"""ChaveTexto\(\s*["']([^"']+)["']\s*\)""")


def test_chaves_usadas_no_codigo_existem_no_pt_br() -> None:
    existentes = Textos.carregar().chaves()
    faltando: dict[str, list[str]] = {}
    for caminho in sorted(DIRETORIO_SRC.rglob("*.py")):
        conteudo = caminho.read_text(encoding="utf-8")
        for chave in PADRAO_CHAVE_TEXTO.findall(conteudo):
            if chave not in existentes:
                relativo = str(caminho.relative_to(RAIZ))
                faltando.setdefault(chave, []).append(relativo)
    assert not faltando, "ChaveTexto apontando para chave inexistente no pt_br.toml: " + "; ".join(
        f"{chave} ({', '.join(origens)})" for chave, origens in sorted(faltando.items())
    )


def test_varredura_encontra_ao_menos_uma_chave() -> None:
    encontradas: set[str] = set()
    for caminho in sorted(DIRETORIO_SRC.rglob("*.py")):
        conteudo = caminho.read_text(encoding="utf-8")
        encontradas.update(PADRAO_CHAVE_TEXTO.findall(conteudo))
    assert encontradas
