from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from tehia.modulos.captura.infra.repositorio import TarefaRepositorioSqlAlchemy
from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import (
    RegistrarPontosCasoDeUso,
    RegistrarPontosIn,
)
from tehia.modulos.pontuacao.infra.repositorio import PontuacaoRepositorioSqlAlchemy
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.resultado import Err, Ok


@pytest.mark.integracao
def test_peso_e_pontos_com_postgres() -> None:
    engine = create_engine(
        "postgresql+psycopg://tehia:tehia@localhost:5433/tehia",
        isolation_level="READ COMMITTED",
    )
    usuario_id = uuid4()
    tarefa_id = uuid4()
    tarefa_alheia_id = uuid4()
    usuario_alheio_id = uuid4()
    tarefa_removida_id = uuid4()
    tarefa_sem_peso_id = uuid4()

    with Session(engine) as sessao:
        sessao.execute(
            text(
                """
                INSERT INTO tarefas (id, usuario_id, peso, status)
                VALUES
                    (:tarefa_id, :usuario_id, NULL, 'ativa'),
                    (:tarefa_alheia_id, :usuario_alheio_id, 5, 'ativa'),
                    (:tarefa_removida_id, :usuario_id, 3, 'removida'),
                    (:tarefa_sem_peso_id, :usuario_id, NULL, 'ativa')
                """
            ),
            {
                "tarefa_id": tarefa_id,
                "usuario_id": usuario_id,
                "tarefa_alheia_id": tarefa_alheia_id,
                "usuario_alheio_id": usuario_alheio_id,
                "tarefa_removida_id": tarefa_removida_id,
                "tarefa_sem_peso_id": tarefa_sem_peso_id,
            },
        )
        sessao.commit()

        tarefas = TarefaRepositorioSqlAlchemy(sessao)
        assert tarefas.alterar_peso(usuario_id, tarefa_id, PesoTarefa.MEDIA)

        pontuacao = PontuacaoRepositorioSqlAlchemy(sessao)
        caso = RegistrarPontosCasoDeUso(tarefas, pontuacao)

        with sessao.begin():
            primeiro = caso.executar(
                RegistrarPontosIn(
                    usuario_id=usuario_id,
                    tarefa_id=tarefa_id,
                    dia_local="2026-12-11",
                    mensagem_id="mensagem-1",
                )
            )
        with sessao.begin():
            segundo = caso.executar(
                RegistrarPontosIn(
                    usuario_id=usuario_id,
                    tarefa_id=tarefa_id,
                    dia_local="2026-12-11",
                    mensagem_id="mensagem-2",
                )
            )

        assert isinstance(primeiro, Ok)
        assert primeiro.valor.pontos_do_dia == 3
        assert primeiro.valor.lancamento_novo is True
        assert isinstance(segundo, Ok)
        assert segundo.valor.pontos_do_dia == 3
        assert segundo.valor.lancamento_novo is False
        assert (
            sessao.execute(
                text("SELECT status FROM tarefas WHERE id = :id"), {"id": tarefa_id}
            ).scalar_one()
            == "concluida"
        )

        assert tarefas.alterar_peso(usuario_id, tarefa_id, PesoTarefa.CRITICA)
        assert pontuacao.pontos_do_dia(usuario_id, "2026-12-11") == 3
        sessao.commit()

        with sessao.begin():
            outra_pessoa = caso.executar(
                RegistrarPontosIn(
                    usuario_id=usuario_id,
                    tarefa_id=tarefa_alheia_id,
                    dia_local="2026-12-11",
                )
            )
            removida = caso.executar(
                RegistrarPontosIn(
                    usuario_id=usuario_id,
                    tarefa_id=tarefa_removida_id,
                    dia_local="2026-12-11",
                )
            )
            sem_peso = caso.executar(
                RegistrarPontosIn(
                    usuario_id=usuario_id,
                    tarefa_id=tarefa_sem_peso_id,
                    dia_local="2026-12-11",
                )
            )

        assert isinstance(outra_pessoa, Err)
        assert isinstance(removida, Err)
        assert isinstance(sem_peso, Err)
        assert pontuacao.pontos_do_dia(usuario_id, "2026-12-11") == 3
