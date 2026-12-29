from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.mensagens import MensagensRecebidasPort


async def purge_expired_pending(connection: AsyncConnection) -> None:
    """Apaga a mensagem pendente com mais de 24 h; o commit é de quem chama."""
    await connection.execute(
        text("DELETE FROM mensagens_pendentes WHERE recebida_em < NOW() - INTERVAL '24 hours'")
    )


class MensagensRecebidasRepositorio(MensagensRecebidasPort):
    def __init__(self, engine: AsyncEngine) -> None:
        self._engine = engine

    async def registrar(self, mensagem: MensagemRecebida) -> bool:
        async with self._engine.begin() as conexao:
            await conexao.execute(
                text(
                    "DELETE FROM mensagens_recebidas WHERE recebida_em < NOW() - INTERVAL '7 days'"
                )
            )
            await purge_expired_pending(conexao)
            inserida = await conexao.execute(
                text(
                    """
                    INSERT INTO mensagens_recebidas (canal, id_externo)
                    VALUES (:canal, :id_externo)
                    ON CONFLICT (canal, id_externo) DO NOTHING
                    RETURNING id_externo
                    """
                ),
                {"canal": mensagem.canal, "id_externo": mensagem.id_externo},
            )
            if inserida.scalar_one_or_none() is not None:
                await conexao.execute(
                    text(
                        """
                        INSERT INTO mensagens_pendentes
                            (canal, id_externo, remetente, tipo, texto, encaminhada)
                        VALUES
                            (:canal, :id_externo, :remetente, :tipo, :texto, :encaminhada)
                        """
                    ),
                    {
                        "canal": mensagem.canal,
                        "id_externo": mensagem.id_externo,
                        "remetente": mensagem.remetente,
                        "tipo": mensagem.tipo,
                        "texto": mensagem.texto,
                        "encaminhada": mensagem.encaminhada,
                    },
                )
                return True

            pendente = await conexao.execute(
                text(
                    """
                    SELECT 1
                    FROM mensagens_pendentes
                    WHERE canal = :canal AND id_externo = :id_externo
                    """
                ),
                {"canal": mensagem.canal, "id_externo": mensagem.id_externo},
            )
            return pendente.scalar_one_or_none() is not None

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
        async with self._engine.begin() as conexao:
            await conexao.execute(
                text(
                    "DELETE FROM mensagens_pendentes "
                    "WHERE canal = 'evolution' AND id_externo = :id_externo"
                ),
                {"id_externo": id_externo},
            )
