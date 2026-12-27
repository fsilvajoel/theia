from string import Formatter

from tehia.modulos.conversa.textos import Textos
from tehia.shared.resultado import Ok

PALAVRAS_PROIBIDAS: tuple[str, ...] = (
    "falhou",
    "atrasad",
    "esqueceu",
    "deveria",
    "preguiça",
    "diagnóstico",
    "remédio",
    "medicação",
    "sintoma",
    "tratamento",
    "humor",
    "saúde",
    "TDAH",
)


def achar_proibidas(texto: str) -> list[str]:
    """Devolve as palavras proibidas encontradas no texto, sem diferenciar maiúsculas."""
    texto_minusculo = texto.lower()
    return [palavra for palavra in PALAVRAS_PROIBIDAS if palavra.lower() in texto_minusculo]


def _variaveis_de_exemplo(modelo: str) -> dict[str, str]:
    """Preenche cada marcador {nome} do texto com um valor neutro."""
    return {campo: "exemplo" for _l, campo, _e, _c in Formatter().parse(modelo) if campo}


def test_textos_do_pt_br_sem_palavras_proibidas() -> None:
    textos = Textos.carregar()
    problemas: list[str] = []
    for chave in sorted(textos.chaves()):
        resultado = textos.renderizar(chave, _variaveis_de_exemplo(textos.textos[chave]))
        assert isinstance(resultado, Ok)
        encontradas = achar_proibidas(resultado.valor)
        if encontradas:
            problemas.append(f"{chave}: {', '.join(encontradas)}")
    assert not problemas, "Textos com palavras proibidas: " + "; ".join(problemas)


def test_textos_do_pt_br_tem_opcoes_curtas() -> None:
    textos = Textos.carregar()
    for chave in sorted(textos.chaves()):
        if not chave.rsplit(".", 1)[-1].startswith("opcao_"):
            continue
        resultado = textos.renderizar(chave)
        assert isinstance(resultado, Ok)
        assert len(resultado.valor) <= 20, f"{chave} tem mais de 20 caracteres: {resultado.valor!r}"
