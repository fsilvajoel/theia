"""Liga o comando META ao módulo de pontuação."""

from tehia.modulos.pontuacao.casos_de_uso.meta import (
    DefinirMetaCasoDeUso,
    SugerirMetaCasoDeUso,
)
from tehia.modulos.pontuacao.fluxos.meta import FluxoMeta
from tehia.modulos.pontuacao.providers.fechamento import RepositorioDias


def montar_fluxo_meta(dias: RepositorioDias) -> FluxoMeta:
    sugerir = SugerirMetaCasoDeUso(dias)
    definir = DefinirMetaCasoDeUso(dias)
    return FluxoMeta(sugerir, definir, dias)
