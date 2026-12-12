import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from string import Formatter

from tehia.shared.conversa.acoes import ChaveTexto
from tehia.shared.erros import Erro
from tehia.shared.resultado import Err, Ok, Resultado


def _achatar(dados: object, prefixo: str, saida: dict[str, str]) -> None:
    """Achata tabelas aninhadas do TOML em chaves com ponto."""
    if not isinstance(dados, dict):
        return
    for chave_bruta, valor in dados.items():
        if not isinstance(chave_bruta, str):
            continue
        chave = f"{prefixo}.{chave_bruta}" if prefixo else chave_bruta
        if isinstance(valor, dict):
            _achatar(valor, chave, saida)
        elif isinstance(valor, str):
            saida[chave] = valor


@dataclass(frozen=True, slots=True)
class Textos:
    """Pacote de textos da Tehia, construído de um dicionário plano chave -> texto."""

    textos: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "textos", dict(self.textos))

    @classmethod
    def carregar(cls, caminho: Path | None = None) -> "Textos":
        """Lê o pt_br.toml ao lado deste módulo (ou o caminho informado) via tomllib."""
        destino = caminho if caminho is not None else Path(__file__).with_name("pt_br.toml")
        with destino.open("rb") as arquivo:
            dados: object = tomllib.load(arquivo)
        plano: dict[str, str] = {}
        _achatar(dados, "", plano)
        return cls(plano)

    def renderizar(
        self, chave: ChaveTexto | str, variaveis: Mapping[str, str] = {}
    ) -> Resultado[str, Erro]:
        """Renderiza o texto da chave, substituindo marcadores {nome} pelas variáveis."""
        modelo = self.textos.get(str(chave))
        if modelo is None:
            return Err(
                Erro(
                    codigo="texto.chave_ausente",
                    mensagem=f"Nenhum texto cadastrado para a chave '{chave}'.",
                )
            )
        for _literal, campo, _especificacao, _conversao in Formatter().parse(modelo):
            if campo is None:
                continue
            nome = campo.split(".")[0].split("[")[0]
            if nome not in variaveis:
                return Err(
                    Erro(
                        codigo="texto.variavel_faltando",
                        mensagem=f"Falta a variável '{nome}' para renderizar '{chave}'.",
                    )
                )
        try:
            return Ok(modelo.format(**dict(variaveis)))
        except (AttributeError, IndexError, KeyError, ValueError):
            return Err(
                Erro(
                    codigo="texto.variavel_faltando",
                    mensagem=f"Falta variável para renderizar '{chave}'.",
                )
            )

    def chaves(self) -> frozenset[str]:
        """Devolve o conjunto de chaves de texto disponíveis."""
        return frozenset(self.textos)
