"""Composição do APAGAR: junta o apagador de cada dono de dados do usuário."""

from sqlalchemy.ext.asyncio import AsyncSession

from tehia.adaptadores.banco.channel_erasures import ApagadorCopiasCanalSQL
from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.exclusao import ApagadorBancoSQL
from tehia.adaptadores.procrastinate.exclusao import ApagadorFilaSQL
from tehia.modulos.captura.tarefa.infra.exclusao import ApagadorTarefasSQL
from tehia.modulos.cards.infra.exclusao import ApagadorCardsSQL
from tehia.modulos.cobranca.infra.exclusao import ApagadorCobrancasSQL
from tehia.modulos.contas.infra.exclusao import ApagadorContasSQL
from tehia.modulos.conversa.app.infra.exclusao import ApagadorAcoesExecutadasSQL
from tehia.modulos.conversa.estado.infra.exclusao import ApagadorEstadoSQL
from tehia.modulos.cutucada.infra.exclusao import ApagadorConvitesSQL
from tehia.modulos.desafios.infra.exclusao import ApagadorDesafiosSQL
from tehia.modulos.guildas.infra.exclusao import ApagadorGuildasSQL
from tehia.modulos.muse.infra.exclusao import ApagadorMuseSQL
from tehia.modulos.perguntas.pergunta.infra.exclusao import ApagadorPerguntasSQL
from tehia.modulos.pontuacao.infra.exclusao import ApagadorPontuacaoSQL
from tehia.modulos.salas.infra.exclusao import ApagadorSalasSQL
from tehia.modulos.turmas.infra.exclusao import ApagadorTurmasSQL
from tehia.modulos.usuarios.usuario.infra.casos_de_uso import ApagarDadosUsuario


def montar_apagar_dados(
    sessao: AsyncSession, *, erase_channel_copies: bool = False
) -> ApagarDadosUsuario:
    """Toda tabela nova com dado de usuário precisa de um apagador nesta lista."""
    return ApagarDadosUsuario(
        sessao,
        (
            # Primeiro: soma os dias ativos ao grupo antes de apagarem as conclusões, e lê os
            # apelidos antes das guildas.
            ApagadorDesafiosSQL(sessao, SqlActiveDays(sessao)),
            ApagadorSalasSQL(sessao),
            # Depois dos desafios: a ordem das travas é desafio e então cobrança.
            ApagadorCobrancasSQL(sessao),
            ApagadorTarefasSQL(sessao),
            ApagadorPontuacaoSQL(sessao),
            ApagadorPerguntasSQL(sessao),
            ApagadorTurmasSQL(sessao),
            ApagadorConvitesSQL(sessao),
            ApagadorCardsSQL(sessao),
            ApagadorGuildasSQL(sessao),
            ApagadorMuseSQL(sessao),
            ApagadorContasSQL(sessao),
            ApagadorEstadoSQL(sessao),
            ApagadorAcoesExecutadasSQL(sessao),
            ApagadorBancoSQL(sessao),
            ApagadorFilaSQL(sessao),
            # Só com a limpeza ligada: senão a pendência guardaria o número à toa.
            *((ApagadorCopiasCanalSQL(sessao),) if erase_channel_copies else ()),
        ),
    )
