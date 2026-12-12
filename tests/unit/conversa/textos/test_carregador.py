from pathlib import Path

from tehia.modulos.conversa.textos import Textos
from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.resultado import Err, Ok


def test_renderizar_com_variavel() -> None:
    textos = Textos({"geral.ola": "Olá, {nome}!"})
    resultado = textos.renderizar("geral.ola", {"nome": "Ana"})
    assert isinstance(resultado, Ok)
    assert resultado.valor == "Olá, Ana!"


def test_renderizar_com_chave_tipado() -> None:
    textos = Textos({"geral.ola": "Olá!"})
    resultado = textos.renderizar(ChaveTexto("geral.ola"))
    assert isinstance(resultado, Ok)
    assert resultado.valor == "Olá!"


def test_renderizar_chave_ausente() -> None:
    textos = Textos({"geral.ola": "Olá!"})
    resultado = textos.renderizar("geral.inexistente")
    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "texto.chave_ausente"


def test_renderizar_variavel_faltando() -> None:
    textos = Textos({"geral.ola": "Olá, {nome}!"})
    resultado = textos.renderizar("geral.ola")
    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "texto.variavel_faltando"


def test_renderizar_variavel_faltando_com_outras_variaveis() -> None:
    textos = Textos({"geral.saudar": "Olá, {nome}! Hoje é {dia}."})
    resultado = textos.renderizar("geral.saudar", {"nome": "Ana"})
    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "texto.variavel_faltando"


def test_chaves() -> None:
    textos = Textos({"geral.ola": "Olá!", "geral.tchau": "Tchau!"})
    assert textos.chaves() == frozenset({"geral.ola", "geral.tchau"})


def test_carregar_pt_br_real() -> None:
    textos = Textos.carregar()
    assert "crise.resposta_fixa" in textos.chaves()
    assert "geral.recomecar" in textos.chaves()
    resultado = textos.renderizar("crise.resposta_fixa")
    assert isinstance(resultado, Ok)
    assert "188" in resultado.valor
    assert "192" in resultado.valor


def test_carregar_achata_tabelas_aninhadas(tmp_path: Path) -> None:
    caminho = tmp_path / "textos.toml"
    caminho.write_text(
        '[geral]\nola = "Olá, {nome}!"\n\n[referencia]\nnota_criada = "Anotei."\n',
        encoding="utf-8",
    )
    textos = Textos.carregar(caminho)
    assert textos.chaves() == frozenset({"geral.ola", "referencia.nota_criada"})
    resultado = textos.renderizar("geral.ola", {"nome": "Joel"})
    assert isinstance(resultado, Ok)
    assert resultado.valor == "Olá, Joel!"
