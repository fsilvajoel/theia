from typing import cast
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from tehia.shared.peso_tarefa import PesoTarefa


class TarefaRepositorioSqlAlchemy:
    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def alterar_peso(
        self,
        usuario_id: UUID,
        tarefa_id: UUID,
        peso: PesoTarefa,
    ) -> bool:
        resultado = cast(
            CursorResult[object],
            self._sessao.execute(
                text(
                    """
                    UPDATE tarefas
                       SET peso = :peso
                     WHERE id = :tarefa_id
                       AND usuario_id = :usuario_id
                       AND status != 'removida'
                    """
                ),
                {
                    "peso": int(peso),
                    "tarefa_id": tarefa_id,
                    "usuario_id": usuario_id,
                },
            ),
        )
        self._sessao.commit()
        return resultado.rowcount == 1

    def concluir(self, usuario_id: UUID, tarefa_id: UUID) -> PesoTarefa | None:
        resultado = cast(
            CursorResult[object],
            self._sessao.execute(
                text(
                    """
                    UPDATE tarefas
                       SET status = 'concluida',
                           concluida_em = COALESCE(concluida_em, NOW())
                     WHERE id = :tarefa_id
                       AND usuario_id = :usuario_id
                       AND status = 'ativa'
                       AND peso IN (1, 3, 5)
                    RETURNING peso
                    """
                ),
                {"tarefa_id": tarefa_id, "usuario_id": usuario_id},
            ),
        )
        peso = resultado.scalar_one_or_none()
        if peso is None:
            consulta = self._sessao.execute(
                text(
                    """
                    SELECT peso
                      FROM tarefas
                     WHERE id = :tarefa_id
                       AND usuario_id = :usuario_id
                       AND status = 'concluida'
                    """
                ),
                {"tarefa_id": tarefa_id, "usuario_id": usuario_id},
            )
            peso = consulta.scalar_one_or_none()
        return PesoTarefa(int(peso)) if peso is not None else None
