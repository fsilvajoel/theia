"""Monta a IA da OpenRouter com cadeia editável em banco e estado por modelo."""

from tehia.adaptadores.banco.sessao import criar_engine_sincrono
from tehia.adaptadores.configuracao.adaptador import ConfiguracaoTabela
from tehia.adaptadores.configuracao.armazenamento import ArmazenamentoSql
from tehia.adaptadores.openrouter.cadeia import ler_cadeia
from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.estado import ArmazenamentoEstadoSql, RegistroEstadoModelos
from tehia.adaptadores.openrouter.ia import OpenRouterIA
from tehia.settings import Settings


def criar_ia_openrouter(settings: Settings, cliente: OpenRouterCliente) -> OpenRouterIA:
    """Cadeia lida da tabela ``configuracao_operacional`` (cache de 45 s), padrão se falhar."""
    engine = criar_engine_sincrono(settings)
    config = ConfiguracaoTabela(settings, ArmazenamentoSql(engine))
    return OpenRouterIA(
        cliente,
        cadeia=lambda: ler_cadeia(config),
        estado=RegistroEstadoModelos(ArmazenamentoEstadoSql(engine)),
    )
