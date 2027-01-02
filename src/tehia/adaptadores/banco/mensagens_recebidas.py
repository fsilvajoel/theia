from datetime import datetime
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.mensagens import MensagensRecebidasPort


async def purge_expired_messages(connection: AsyncConnection) -> None:
    """Apaga a dedupe com mais de 7 dias e a pendente com mais de 24 h; o commit é de quem chama."""
    await connection.execute(
        text("DELETE FROM mensagens_recebidas WHERE recebida_em < NOW() - INTERVAL '7 days'")
    )
    await connection.execute(
        text("DELETE FROM mensagens_pendentes WHERE recebida_em < NOW() - INTERVAL '24 hours'")
    )


# Uma instrução só, logo atômica: a pendente nasce apenas junto com o registro novo.
_REGISTER: Final = text(
    """
    WITH inserted AS (
        INSERT INTO mensagens_recebidas (canal, id_externo)
        VALUES (:canal, :id_externo)
        ON CONFLICT (canal, id_externo) DO NOTHING
        RETURNING canal, id_externo
    ), pending AS (
        INSERT INTO mensagens_pendentes
            (canal, id_externo, remetente, tipo, texto, encaminhada)
        SELECT canal, id_externo, :remetente, :tipo, :texto, :encaminhada
          FROM inserted
        RETURNING 1
    )
    SELECT count(*) FROM pending
    """
)

# Instrução à parte: com outra entrega em paralelo, a de cima não enxergaria a pendente dela.
_IS_PENDING: Final = text(
    """
    SELECT 1
    FROM mensagens_pendentes
    WHERE canal = :canal AND id_externo = :id_externo
    """
)


class MensagensRecebidasRepositorio(MensagensRecebidasPort):
    def __init__(self, engine: AsyncEngine) -> None:
        # Cada operação é uma instrução: sem BEGIN/COMMIT, uma ida ao banco cada.
        self._engine = engine.execution_options(isolation_level="AUTOCOMMIT")

    async def registrar(self, mensagem: MensagemRecebida) -> bool:
        """Verdadeiro se é nova ou se ainda está pendente (cabe enfileirar)."""
        key = {"canal": mensagem.canal, "id_externo": mensagem.id_externo}
        async with self._engine.connect() as conexao:
            inserted = await conexao.execute(
                _REGISTER,
                {
                    **key,
                    "remetente": mensagem.remetente,
                    "tipo": mensagem.tipo,
                    "texto": mensagem.texto,
                    "encaminhada": mensagem.encaminhada,
                },
            )
            if inserted.scalar_one():
                return True
            pending = await conexao.execute(_IS_PENDING, key)
            return pending.scalar_one_or_none() is not None

    async def buscar_pendente(self, id_externo: str) -> MensagemRecebida | None:
        async with self._engine.connect() as conexao:
            resultado = await conexao.execute(
                text(
                    """
                    SELECT canal, id_externo, remetente, tipo, texto, encaminhada, recebida_em
                    FROM mensagens_pendentes
                    WHERE canal = 'evolution' AND id_externo = :id_externo
                    """
                ),
                {"id_externo": id_externo},
            )
            linha = resultado.mappings().one_or_none()

        if linha is None:
            return None
        recebida_em = linha["recebida_em"]
        recebida_em_texto = recebida_em.isoformat() if isinstance(recebida_em, datetime) else ""
        return MensagemRecebida(
            canal=str(linha["canal"]),
            id_externo=str(linha["id_externo"]),
            remetente=str(linha["remetente"]),
            tipo=str(linha["tipo"]),
            texto=str(linha["texto"]),
            encaminhada=bool(linha["encaminhada"]),
            recebida_em=recebida_em_texto,
        )

    async def concluir(self, id_externo: str) -> None:
        async with self._engine.connect() as conexao:
            await conexao.execute(
                text(
                    "DELETE FROM mensagens_pendentes "
                    "WHERE canal = 'evolution' AND id_externo = :id_externo"
                ),
                {"id_externo": id_externo},
            )
