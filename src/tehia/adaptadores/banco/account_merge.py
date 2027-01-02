"""Junta duas contas no Postgres, tabela por tabela (ver ``account_merge_rules``).

Em cada instrução, ``:s`` é a conta que fica, ``:a`` a absorvida e ``:a_text`` o id dela
como texto. A ordem importa: chaves únicas e cascatas estão anotadas onde pesam.
"""

from datetime import datetime
from typing import Final
from uuid import UUID

from sqlalchemy import TextClause, text
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.desafios.dominio.board import group_goal
from tehia.modulos.muse.infra.repository import SqlMuseRepository
from tehia.modulos.usuarios.usuario.dominio import DEFAULT_CHECKIN_TIME
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.account_merge import AccountMergePort


def _statements(*sql: str) -> tuple[TextClause, ...]:
    return tuple(text(statement) for statement in sql)


_LOCK_ACCOUNT: Final = text(
    "SELECT canal, telefone, status, horario_checkin FROM usuarios WHERE id = :user FOR UPDATE"
)

_ADVISORY_LOCK: Final = text("SELECT pg_advisory_xact_lock(hashtext(:key))")

# Depois da trava consultiva: desafios, guildas, turmas e sequências, sempre na ordem do id.
_ROW_LOCKS: Final = _statements(
    """
    SELECT id FROM desafios
     WHERE dono_id IN (:s, :a) OR criador_id IN (:s, :a)
        OR id IN (SELECT desafio_id FROM participacoes WHERE usuario_id IN (:s, :a))
     ORDER BY id FOR UPDATE
    """,
    """
    SELECT id FROM guildas
     WHERE id IN (SELECT guilda_id FROM membros WHERE usuario_id IN (:s, :a))
     ORDER BY id FOR UPDATE
    """,
    """
    SELECT id FROM turmas
     WHERE id IN (SELECT turma_id FROM inscricoes_turma WHERE usuario_id IN (:s, :a)
                  UNION SELECT turma_id FROM fila_espera WHERE usuario_id IN (:s, :a))
     ORDER BY id FOR UPDATE
    """,
    "SELECT usuario_id FROM sequencias WHERE usuario_id IN (:s, :a) ORDER BY usuario_id FOR UPDATE",
)

# Desafios com meta já fixada em que as duas contas participavam: a pessoa contou duas vezes.
_DOUBLE_COUNTED: Final = text(
    """
    SELECT d.id, d.meta, d.duracao FROM desafios d
     WHERE d.meta IS NOT NULL
       AND EXISTS (SELECT 1 FROM participacoes WHERE desafio_id = d.id AND usuario_id = :s)
       AND EXISTS (SELECT 1 FROM participacoes WHERE desafio_id = d.id AND usuario_id = :a)
    """
)
_SET_GOAL: Final = text("UPDATE desafios SET meta = :goal WHERE id = :challenge")

_MOVE: Final = _statements(
    # Quem desligou o resumo em uma das contas continua sem ele.
    "UPDATE usuarios SET resumo_noturno = resumo_noturno AND "
    "(SELECT resumo_noturno FROM usuarios WHERE id = :a) WHERE id = :s",
    # Horário: o da conta que fica, senão o da outra. A pergunta já feita e o envio do dia
    # contam para a pessoa, não para a conta.
    "UPDATE usuarios AS s SET "
    "resumo_horario = COALESCE(s.resumo_horario, a.resumo_horario), "
    "resumo_perguntado_em = LEAST(s.resumo_perguntado_em, a.resumo_perguntado_em), "
    "resumo_ultimo_dia = GREATEST(s.resumo_ultimo_dia, a.resumo_ultimo_dia) "
    "FROM usuarios AS a WHERE s.id = :s AND a.id = :a",
    # Vale a meta da conta que fica; sem ela, a da outra.
    "UPDATE usuarios SET meta_diaria = COALESCE(meta_diaria, "
    "(SELECT meta_diaria FROM usuarios WHERE id = :a)) WHERE id = :s",
    # O registro versionado do aceite não se perde com a conta absorvida.
    "UPDATE usuarios SET (consentiu_em, termo_versao) = "
    "(SELECT consentiu_em, termo_versao FROM usuarios WHERE id = :a) "
    "WHERE id = :s AND termo_versao IS NULL "
    "AND (SELECT termo_versao FROM usuarios WHERE id = :a) IS NOT NULL",
    "UPDATE acessos SET usuario_id = :s WHERE usuario_id = :a",
    "UPDATE sessoes_web SET usuario_id = :s WHERE usuario_id = :a",
    "UPDATE tarefas SET usuario_id = :s WHERE usuario_id = :a",
    "UPDATE pontos_eventos SET usuario_id = :s WHERE usuario_id = :a",
    "UPDATE eventos SET usuario_id = :s WHERE usuario_id = :a",
    "UPDATE desafios SET dono_id = :s WHERE dono_id = :a",
    "UPDATE desafios SET criador_id = :s WHERE criador_id = :a",
)

_CHALLENGES: Final = _statements(
    # Reações cruzadas saem antes, para ninguém passar a reagir em si.
    """
    DELETE FROM reacoes r USING marcacoes m
     WHERE r.marcacao_id = m.id
       AND ((r.usuario_id = :a AND m.usuario_id = :s)
            OR (r.usuario_id = :s AND m.usuario_id = :a))
    """,
    # A participação da sobrevivente existe antes de as marcações e presenças mudarem de dono.
    """
    INSERT INTO participacoes (desafio_id, usuario_id, entrou_em, aparece_no_cartao)
    SELECT desafio_id, :s, entrou_em,
        -- A autorização é do apelido: não vale para outro que a conta que fica já tenha.
        aparece_no_cartao AND NOT EXISTS (SELECT 1 FROM apelidos WHERE usuario_id = :s)
      FROM participacoes WHERE usuario_id = :a
    ON CONFLICT (desafio_id, usuario_id)
    DO UPDATE SET entrou_em = LEAST(participacoes.entrou_em, EXCLUDED.entrou_em),
        -- No mesmo desafio, a autorização só vale se as duas participações autorizavam.
        aparece_no_cartao = participacoes.aparece_no_cartao AND EXISTS (
            SELECT 1 FROM participacoes AS other
            WHERE other.usuario_id = :a AND other.desafio_id = EXCLUDED.desafio_id
            AND other.aparece_no_cartao)
    """,
    # Mesmo dia: a marcação que fica herda as reações da outra.
    """
    INSERT INTO reacoes (marcacao_id, usuario_id)
    SELECT kept.id, r.usuario_id FROM marcacoes gone
      JOIN marcacoes kept ON kept.desafio_id = gone.desafio_id AND kept.dia = gone.dia
                         AND kept.usuario_id = :s
      JOIN reacoes r ON r.marcacao_id = gone.id
     WHERE gone.usuario_id = :a
    ON CONFLICT DO NOTHING
    """,
    """
    DELETE FROM marcacoes gone USING marcacoes kept
     WHERE gone.usuario_id = :a AND kept.usuario_id = :s
       AND kept.desafio_id = gone.desafio_id AND kept.dia = gone.dia
    """,
    "UPDATE marcacoes SET usuario_id = :s WHERE usuario_id = :a",
    "INSERT INTO reacoes (marcacao_id, usuario_id) "
    "SELECT marcacao_id, :s FROM reacoes WHERE usuario_id = :a ON CONFLICT DO NOTHING",
    "DELETE FROM reacoes WHERE usuario_id = :a",
    # Presenças antes de apagar a participação: a FK apagaria em cascata.
    """
    UPDATE salas_presencas kept
       SET resposta = gone.resposta, respondida_em = gone.respondida_em
      FROM salas_presencas gone
     WHERE kept.usuario_id = :s AND gone.usuario_id = :a AND gone.sessao_id = kept.sessao_id
       AND kept.resposta IS NULL AND gone.resposta IS NOT NULL
    """,
    """
    DELETE FROM salas_presencas gone USING salas_presencas kept
     WHERE gone.usuario_id = :a AND kept.usuario_id = :s AND kept.sessao_id = gone.sessao_id
    """,
    "UPDATE salas_presencas SET usuario_id = :s WHERE usuario_id = :a",
    "DELETE FROM participacoes WHERE usuario_id = :a",
    "INSERT INTO salas_avisos_ligados (usuario_id, ligado_em) "
    "SELECT :s, ligado_em FROM salas_avisos_ligados WHERE usuario_id = :a ON CONFLICT DO NOTHING",
    "DELETE FROM salas_avisos_ligados WHERE usuario_id = :a",
    "INSERT INTO salas_avisos_enviados (usuario_id, dia, enviado_em) "
    "SELECT :s, dia, enviado_em FROM salas_avisos_enviados WHERE usuario_id = :a "
    "ON CONFLICT DO NOTHING",
    "DELETE FROM salas_avisos_enviados WHERE usuario_id = :a",
    "INSERT INTO dias_guardados (usuario_id, dia) "
    "SELECT :s, dia FROM dias_guardados WHERE usuario_id = :a ON CONFLICT DO NOTHING",
    "DELETE FROM dias_guardados WHERE usuario_id = :a",
    """
    INSERT INTO desafios_gratis (usuario_id, usado_em)
    SELECT :s, usado_em FROM desafios_gratis WHERE usuario_id = :a
    ON CONFLICT (usuario_id)
    DO UPDATE SET usado_em = LEAST(desafios_gratis.usado_em, EXCLUDED.usado_em)
    """,
    "DELETE FROM desafios_gratis WHERE usuario_id = :a",
)

_SCORE: Final = _statements(
    # Meta, bateria e fechamento são os da sobrevivente; os pontos somam.
    """
    UPDATE dias kept
       SET pontos = kept.pontos + gone.pontos,
           na_meta = kept.na_meta OR gone.na_meta OR kept.pontos + gone.pontos >= kept.meta
      FROM dias gone
     WHERE kept.usuario_id = :s AND gone.usuario_id = :a AND gone.dia_local = kept.dia_local
    """,
    """
    DELETE FROM dias gone USING dias kept
     WHERE gone.usuario_id = :a AND kept.usuario_id = :s AND kept.dia_local = gone.dia_local
    """,
    "UPDATE dias SET usuario_id = :s WHERE usuario_id = :a",
    # ``GREATEST`` ignora nulo; datas e semanas em texto ISO ordenam como texto. A quebra
    # acompanha a linha do ``ultimo_dia`` mais recente (empate: a da sobrevivente).
    """
    UPDATE sequencias kept
       SET atual = GREATEST(kept.atual, gone.atual),
           maior = GREATEST(kept.maior, gone.maior),
           ultimo_dia = GREATEST(kept.ultimo_dia, gone.ultimo_dia),
           coringa_usado_semana =
               GREATEST(kept.coringa_usado_semana, gone.coringa_usado_semana),
           resgate_usado_em = GREATEST(kept.resgate_usado_em, gone.resgate_usado_em),
           quebrada_em = CASE WHEN COALESCE(gone.ultimo_dia, '') > COALESCE(kept.ultimo_dia, '')
                              THEN gone.quebrada_em ELSE kept.quebrada_em END,
           antes_da_quebra =
               CASE WHEN COALESCE(gone.ultimo_dia, '') > COALESCE(kept.ultimo_dia, '')
                    THEN gone.antes_da_quebra ELSE kept.antes_da_quebra END
      FROM sequencias gone
     WHERE kept.usuario_id = :s AND gone.usuario_id = :a
    """,
    "DELETE FROM sequencias WHERE usuario_id = :a "
    "AND EXISTS (SELECT 1 FROM sequencias WHERE usuario_id = :s)",
    "UPDATE sequencias SET usuario_id = :s WHERE usuario_id = :a",
    "DELETE FROM consentimentos_bateria WHERE usuario_id = :a "
    "AND EXISTS (SELECT 1 FROM consentimentos_bateria WHERE usuario_id = :s)",
    "UPDATE consentimentos_bateria SET usuario_id = :s WHERE usuario_id = :a",
    "DELETE FROM cards gone USING cards kept WHERE gone.user_id = :a AND kept.user_id = :s "
    "AND kept.challenge_day = gone.challenge_day",
    "UPDATE cards SET user_id = :s WHERE user_id = :a",
)

_GROUPS: Final = _statements(
    "DELETE FROM apelidos WHERE usuario_id = :a "
    "AND EXISTS (SELECT 1 FROM apelidos WHERE usuario_id = :s)",
    "UPDATE apelidos SET usuario_id = :s WHERE usuario_id = :a",
    """
    INSERT INTO membros (guilda_id, usuario_id, entrou_em)
    SELECT guilda_id, :s, entrou_em FROM membros WHERE usuario_id = :a
    ON CONFLICT (guilda_id, usuario_id)
    DO UPDATE SET entrou_em = LEAST(membros.entrou_em, EXCLUDED.entrou_em)
    """,
    "DELETE FROM membros WHERE usuario_id = :a",
    """
    INSERT INTO inscricoes_turma (turma_id, usuario_id, inscrito_em)
    SELECT turma_id, :s, inscrito_em FROM inscricoes_turma WHERE usuario_id = :a
    ON CONFLICT (turma_id, usuario_id)
    DO UPDATE SET inscrito_em = LEAST(inscricoes_turma.inscrito_em, EXCLUDED.inscrito_em)
    """,
    "DELETE FROM inscricoes_turma WHERE usuario_id = :a",
    # Depois das inscrições: quem já está inscrita não ocupa fila.
    "DELETE FROM fila_espera f WHERE f.usuario_id IN (:s, :a) AND EXISTS "
    "(SELECT 1 FROM inscricoes_turma i WHERE i.turma_id = f.turma_id AND i.usuario_id = :s)",
    "DELETE FROM fila_espera gone USING fila_espera kept WHERE gone.usuario_id = :a "
    "AND kept.usuario_id = :s AND kept.turma_id = gone.turma_id",
    "UPDATE fila_espera SET usuario_id = :s WHERE usuario_id = :a",
    "DELETE FROM convites WHERE usuario_id = :a "
    "AND EXISTS (SELECT 1 FROM convites WHERE usuario_id = :s)",
    "UPDATE convites SET usuario_id = :s WHERE usuario_id = :a",
    # O convite entre as duas viraria autoconvite, que o CHECK recusa.
    "DELETE FROM entradas_convite WHERE (convidado_id = :a AND convidante_id = :s) "
    "OR (convidado_id = :s AND convidante_id = :a)",
    "DELETE FROM entradas_convite WHERE convidado_id = :a "
    "AND EXISTS (SELECT 1 FROM entradas_convite WHERE convidado_id = :s)",
    "UPDATE entradas_convite SET convidado_id = :s WHERE convidado_id = :a",
    "UPDATE entradas_convite SET convidante_id = :s WHERE convidante_id = :a",
)

# Tokens e códigos de autorização seguem o ``link_id``.
_MUSE: Final = _statements(
    "DELETE FROM muse_links WHERE user_id = :a "
    "AND EXISTS (SELECT 1 FROM muse_links WHERE user_id = :s)",
    "UPDATE muse_links SET user_id = :s WHERE user_id = :a",
    "DELETE FROM muse_link_codes WHERE user_id = :a",
)

_DISCARD: Final = _statements(
    "DELETE FROM estado_conversa WHERE usuario_id = :a",
    "DELETE FROM perguntas WHERE usuario_id = :a",
    "DELETE FROM acoes_desfazer WHERE usuario_id = :a",
    "DELETE FROM acoes_executadas WHERE strpos(chave, :a_text) > 0",
    "DELETE FROM agendamentos WHERE strpos(chave, :a_text) > 0",
    # Nunca por telefone nem ``lock``: depois da junção eles são da sobrevivente.
    "DELETE FROM procrastinate_jobs WHERE status = 'todo' AND args->>'usuario_id' = :a_text",
    # Jobs já encerrados ficam no histórico, sem o id de uma conta que não existe mais.
    "UPDATE procrastinate_jobs SET args = args - 'usuario_id' "
    "WHERE status NOT IN ('todo', 'doing') AND args->>'usuario_id' = :a_text",
    "DELETE FROM whatsapp_link_codes WHERE user_id IN (:s, :a) OR phone_user_id IN (:s, :a)",
    "DELETE FROM whatsapp_link_attempts WHERE user_id = :a",
)

# Por último: quem trava cobrança já travou os desafios.
_CHARGES: Final = _statements("UPDATE cobrancas SET usuario_id = :s WHERE usuario_id = :a")

_STEPS: Final = (_MOVE, _CHALLENGES, _SCORE, _GROUPS, _MUSE, _DISCARD, _CHARGES)

_DELETE_ACCOUNT: Final = text("DELETE FROM usuarios WHERE id = :a")

_UPDATE_SURVIVOR: Final = text(
    """
    UPDATE usuarios
       SET canal = CASE WHEN telefone IS NULL AND CAST(:phone AS TEXT) IS NOT NULL
                        THEN CAST(:channel AS TEXT) ELSE canal END,
           telefone = COALESCE(telefone, CAST(:phone AS TEXT)),
           -- Com telefone há check-in: o horário da conta, o da absorvida ou o padrão.
           horario_checkin = CASE WHEN COALESCE(telefone, CAST(:phone AS TEXT)) IS NULL
               THEN horario_checkin
               ELSE COALESCE(horario_checkin, CAST(:checkin AS TIME)) END,
           status = CASE WHEN CAST(:paused AS BOOLEAN) THEN 'pausado' ELSE status END
     WHERE id = :s
    """
)

_DETACH_ACCOUNT: Final = text(
    "UPDATE usuarios SET canal = 'web', telefone = NULL, horario_checkin = NULL, "
    "aviso_web_desde = NULL WHERE id = :user"
)
_DETACH_PERSONAL: Final = _statements(
    "DELETE FROM estado_conversa WHERE usuario_id = :user",
    "DELETE FROM perguntas WHERE usuario_id = :user",
    "DELETE FROM acoes_desfazer WHERE usuario_id = :user",
    "DELETE FROM procrastinate_jobs WHERE status = 'todo' AND args->>'usuario_id' = :user_text",
    "DELETE FROM mensagens_pendentes WHERE canal = :channel AND remetente = :phone",
    "DELETE FROM whatsapp_link_codes WHERE user_id = :user OR phone_user_id = :user",
)


class SqlAccountMerge(AccountMergePort):
    """Só executa na sessão recebida: o commit é de quem chama."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def lock_accounts(self, first: UsuarioId, second: UsuarioId) -> bool:
        """Ver ``AccountMergePort``."""
        found = 0
        for user_id in sorted({first, second}):
            result = await self._session.execute(_LOCK_ACCOUNT, {"user": user_id})
            found += result.first() is not None
        return found == 2

    async def merge(self, survivor_id: UsuarioId, absorbed_id: UsuarioId, now: datetime) -> None:
        """Ver ``AccountMergePort``. ``now`` não é usado: nada ganha data nova.

        ``ValueError`` se as duas são a mesma ou uma não existe, antes de gravar qualquer coisa.
        """
        if survivor_id == absorbed_id:
            raise ValueError("não se junta uma conta com ela mesma")
        if not await self.lock_accounts(survivor_id, absorbed_id):
            raise ValueError("conta inexistente")
        params: dict[str, UUID | str] = {
            "s": survivor_id,
            "a": absorbed_id,
            "a_text": str(absorbed_id),
        }
        absorbed = (await self._session.execute(_LOCK_ACCOUNT, {"user": absorbed_id})).one()
        survivor = (await self._session.execute(_LOCK_ACCOUNT, {"user": survivor_id})).one()
        await self._lock_related(survivor_id, absorbed_id, params)
        await self._lower_goals(params)
        for step in _STEPS:
            for statement in step:
                await self._session.execute(statement, params)
        # A absorvida sai antes: ``(canal, telefone)`` é único.
        await self._session.execute(_DELETE_ACCOUNT, params)
        await self._session.execute(
            _UPDATE_SURVIVOR,
            {
                "s": survivor_id,
                "channel": absorbed.canal,
                "phone": absorbed.telefone,
                "checkin": absorbed.horario_checkin or DEFAULT_CHECKIN_TIME,
                "paused": "pausado" in (survivor.status, absorbed.status),
            },
        )

    async def detach_phone(self, user_id: UsuarioId) -> bool:
        """Ver ``AccountMergePort``. O vínculo do Muse sai junto."""
        account = (await self._session.execute(_LOCK_ACCOUNT, {"user": user_id})).one_or_none()
        if account is None or account.telefone is None:
            return False
        params = {
            "user": user_id,
            "user_text": str(user_id),
            "channel": account.canal,
            "phone": account.telefone,
        }
        for statement in _DETACH_PERSONAL:
            await self._session.execute(statement, params)
        await SqlMuseRepository(self._session).unlink(user_id)
        await self._session.execute(_DETACH_ACCOUNT, params)
        return True

    async def _lock_related(
        self, survivor_id: UsuarioId, absorbed_id: UsuarioId, params: dict[str, UUID | str]
    ) -> None:
        """Trava consultiva de guilda (o WhatsApp não trava a conta) e depois as linhas.

        A trava ``desafios:{id}`` não é precisa: quem a pega segura antes a linha da conta,
        que ``lock_accounts`` já tem.
        """
        for user_id in sorted((survivor_id, absorbed_id)):
            await self._session.execute(_ADVISORY_LOCK, {"key": f"guildas:{user_id}"})
        for statement in _ROW_LOCKS:
            await self._session.execute(statement, params)

    async def _lower_goals(self, params: dict[str, UUID | str]) -> None:
        """Meta fixada com a pessoa contada duas vezes: recalcula com um participante a menos.

        Roda antes de as participações mudarem. A meta é o teto de 60% de ``n * duração``,
        então ``n`` é a parte inteira de ``meta * 5 / (3 * duração)``.
        """
        rows = (await self._session.execute(_DOUBLE_COUNTED, params)).all()
        for row in rows:
            people = row.meta * 5 // (3 * row.duracao)
            goal = group_goal(max(people - 1, 1), row.duracao)
            await self._session.execute(_SET_GOAL, {"goal": goal, "challenge": row.id})
