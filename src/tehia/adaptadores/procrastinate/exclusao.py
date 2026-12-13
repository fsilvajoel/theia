from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.shared.portas.exclusao import ApagadorDadosPort, TitularDados
from tehia.shared.portas.fila import chave_lock_conversa

# Jobs do motor levam o titular nos args; os do webhook levam só o mensagem_id
# e o titular aparece no lock da conversa (resumo de canal e telefone).
_DO_TITULAR = """(
    args->>'usuario_id' = :u
    OR (args->'entrada'->>'canal' = :c AND args->'entrada'->>'remetente' = :t)
    OR lock = :l
)"""


class ApagadorFilaSQL(ApagadorDadosPort):
    """Jobs do Procrastinate (``procrastinate_events`` cai em cascata).

    Um job em execução não pode ser apagado, porque a fila falha ao
    finalizá-lo: dele saem só os dados pessoais e o lock. Limpar o lock é
    seguro: os demais jobs da conversa já foram apagados aqui, e o que ainda
    roda pertence a um usuário que deixa de existir; uma mensagem nova do
    mesmo telefone começa outro cadastro, sem estado em comum com ele. Sem
    isso o resumo do telefone ficaria no job finalizado.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def apagar(self, titular: TitularDados) -> None:
        parametros = {
            "u": str(titular.usuario_id),
            "c": titular.canal,
            "t": titular.telefone,
            "l": (
                chave_lock_conversa(titular.canal, titular.telefone)
                if titular.canal is not None and titular.telefone is not None
                else None
            ),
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
