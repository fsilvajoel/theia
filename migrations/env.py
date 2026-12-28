import os

from alembic import context
from sqlalchemy import engine_from_config, pool

from tehia.adaptadores.banco.eventos import EventoModelo
from tehia.adaptadores.banco.url_migracao import url_para_alembic
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.cards.infra.modelo import CardModel
from tehia.modulos.conversa.app.infra.registro_execucao import AcaoExecutadaModelo
from tehia.modulos.conversa.estado.infra.modelo import EstadoConversaModelo
from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.pontuacao.infra.modelo import (
    DiaModelo,
    PontoEventoModelo,
    SequenciaModelo,
)
from tehia.modulos.turmas.infra.modelo import (
    FilaEsperaModelo,
    InscricaoModelo,
    TurmaModelo,
)
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.observabilidade.logs import configurar_logs

config = context.config

# No modo offline (--sql) o stdout é o próprio SQL: não misturar log nele.
if not context.is_offline_mode():
    configurar_logs("migrar")

# DATABASE_URL (a mesma da aplicação, ex.: serviço ``migrar`` do compose) manda;
# o sqlalchemy.url do alembic.ini é só a reserva do desenvolvimento local.
# ``%`` dobrado: o configparser do Alembic interpola o valor.
config.set_main_option(
    "sqlalchemy.url",
    url_para_alembic(
        os.environ.get("DATABASE_URL"), config.get_main_option("sqlalchemy.url")
    ).replace("%", "%%"),
)

MODELOS = (
    AcaoExecutadaModelo,
    CardModel,
    DiaModelo,
    EstadoConversaModelo,
    EventoModelo,
    FilaEsperaModelo,
    InscricaoModelo,
    PerguntaModelo,
    PontoEventoModelo,
    SequenciaModelo,
    TarefaModelo,
    TurmaModelo,
    UsuarioModelo,
)
# Modelos da mesma Base compartilham o metadata: entra uma vez só.
target_metadata = list(dict.fromkeys(modelo.metadata for modelo in MODELOS))
TABELAS = {modelo.__tablename__ for modelo in MODELOS}


def include_name(name: str | None, type_: str, parent_names: object) -> bool:
    # Só tabelas com modelo ORM entram no autogenerate; as demais existem apenas em SQL.
    return type_ != "table" or name in TABELAS


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_name=include_name,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
        # Erro de migração não pode mostrar os valores da consulta.
        hide_parameters=True,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            include_name=include_name,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
