from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from tehia.adaptadores.banco.eventos import EventoModelo
from tehia.modulos.captura.tarefa.infra.modelo import TarefaModelo
from tehia.modulos.conversa.app.infra.registro_execucao import AcaoExecutadaModelo
from tehia.modulos.conversa.estado.infra.modelo import EstadoConversaModelo
from tehia.modulos.perguntas.pergunta.infra.modelo import PerguntaModelo
from tehia.modulos.pontuacao.infra.modelo import (
    DiaModelo,
    PontoEventoModelo,
    SequenciaModelo,
)
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

MODELOS = (
    AcaoExecutadaModelo,
    DiaModelo,
    EstadoConversaModelo,
    EventoModelo,
    PerguntaModelo,
    PontoEventoModelo,
    SequenciaModelo,
    TarefaModelo,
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
