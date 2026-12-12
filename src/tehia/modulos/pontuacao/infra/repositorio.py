from typing import cast
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento


class PontuacaoRepositorioSqlAlchemy:
    def __init__(self, sessao: Session) -> None:
        self._sessao = sessao

    def registrar(self, evento: PontoEvento) -> bool:
        resultado = cast(
            CursorResult[object],
            self._sessao.execute(
                text(
                    """
                    INSERT INTO pontos_eventos (
                        id, usuario_id, tarefa_id, mensagem_id, pontos, dia_local
                    )
                    VALUES (
                        :id, :usuario_id, :tarefa_id, :mensagem_id, :pontos, :dia_local
                    )
                    ON CONFLICT (tarefa_id) DO NOTHING
                    """
                ),
                {
                    "id": evento.id,
                    "usuario_id": evento.usuario_id,
                    "tarefa_id": evento.tarefa_id,
                    "mensagem_id": evento.mensagem_id,
                    "pontos": int(evento.pontos),
                    "dia_local": evento.dia_local,
                },
            ),
        )
        return bool(resultado.rowcount)

    def pontos_do_dia(self, usuario_id: UUID, dia_local: str) -> int:
        resultado = self._sessao.execute(
            text(
                """
                SELECT COALESCE(SUM(pontos), 0)
                  FROM pontos_eventos
                 WHERE usuario_id = :usuario_id
                   AND dia_local = :dia_local
                """
            ),
            {"usuario_id": usuario_id, "dia_local": dia_local},
        )
        valor = resultado.scalar_one()
        return int(valor)
