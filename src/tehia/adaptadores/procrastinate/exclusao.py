from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados

_DO_TITULAR = """(
    args->>'usuario_id' = :u
    OR (args->'entrada'->>'canal' = :c AND args->'entrada'->>'remetente' = :t)
)"""


class ApagadorFilaSQL(ApagadorDadosPort):
    """Jobs do Procrastinate (``procrastinate_events`` cai em cascata).

    Um job em execução não pode ser apagado, porque a fila falha ao
    finalizá-lo: dele saem só os dados pessoais e o lock.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        parametros = {
            "u": str(titular.usuario_id),
            "c": titular.canal,
            "t": titular.telefone,
        }
        await self._sessao.execute(
            text(f"DELETE FROM procrastinate_jobs WHERE status <> 'doing' AND {_DO_TITULAR}"),  # noqa: S608
            parametros,
        )
        await self._sessao.execute(
            text(
                "UPDATE procrastinate_jobs SET lock = NULL, "  # noqa: S608
                "args = (args - 'usuario_id' - 'dados' - 'id_evento') "
                "#- '{entrada,remetente}' #- '{entrada,texto}' "
                f"WHERE status = 'doing' AND {_DO_TITULAR}"
            ),
            parametros,
        )
