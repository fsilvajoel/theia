"""Operação do teste dos desafios, por linha de comando.

python -m tehia.apps.worker.desafios_admin liberar <código>
python -m tehia.apps.worker.desafios_admin resumo
python -m tehia.apps.worker.desafios_admin pendencias
python -m tehia.apps.worker.desafios_admin estornar <código>

``pendencias`` lista as cobranças que pedem conferência. ``estornar`` devolve no provedor, pelo
código da cobrança ou pelo código de liberação do desafio.

Nada do que sai daqui identifica alguém: só contagens, sem apelido, e-mail ou id.
"""

import argparse
import asyncio
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from tehia.adaptadores.banco.dias_ativos import SqlActiveDays
from tehia.adaptadores.banco.sessao import criar_engine
from tehia.adaptadores.relogio.sistema import RelogioSistema
from tehia.apps.worker.charges import Charging, build_charging
from tehia.modulos.cobranca.casos_de_uso.charges import RefundOutcome
from tehia.modulos.cobranca.dominio.charge import Charge
from tehia.modulos.desafios.casos_de_uso.manage import ManageChallenges
from tehia.modulos.desafios.dominio.challenge import Challenge, local_day
from tehia.modulos.desafios.infra.repository import SqlChallengeRepository
from tehia.settings import Settings
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.pagamento import PaymentRejected, PaymentUnavailable
from tehia.shared.tempo import agora_utc

# "3º dia" é o dia da entrada mais dois.
_THIRD_DAY_OFFSET: Final = timedelta(days=2)

_GROUPS: Final = text("SELECT count(*) FROM desafios")

# Primeira entrada de cada pessoa entre as participações que existem.
_ENTRIES: Final = text(
    """
    SELECT p.usuario_id,
           min(p.entrou_em) AS entrou_em,
           COALESCE(u.fuso, 'America/Sao_Paulo') AS fuso
      FROM participacoes p
      LEFT JOIN usuarios u ON u.id = p.usuario_id
     GROUP BY p.usuario_id, u.fuso
    """
)

# Convite aceito: quem participa e não criou o desafio.
_ACCEPTED: Final = text(
    """
    SELECT count(p.usuario_id) FILTER (
               WHERE p.usuario_id IS DISTINCT FROM d.criador_id
           ) AS aceitos
      FROM desafios d
      LEFT JOIN participacoes p ON p.desafio_id = d.id
     GROUP BY d.id
     ORDER BY aceitos DESC
    """
)

# O primeiro desafio nasce liberado (``liberado_em = criado_em``). Do segundo em diante,
# a data vem depois, do comando ``liberar``.
_PAID_RELEASES: Final = text(
    "SELECT count(*) FROM desafios WHERE liberado_em IS NOT NULL AND liberado_em <> criado_em"
)


@dataclass(frozen=True, slots=True)
class Summary:
    groups: int
    people: int
    eligible_third_day: int
    """Pessoas cujo 3º dia já terminou."""
    returned_third_day: int
    accepted_per_challenge: tuple[int, ...]
    """Do maior para o menor, para não apontar qual é o desafio."""
    paid_releases: int
    """Desafios a partir do segundo que foram liberados."""


async def release(session: AsyncSession, code: str, now: datetime) -> Challenge | None:
    """Libera pelo código, sem commit; ``None`` se o código não existe."""
    # Liberar não usa o segredo do convite.
    manage = ManageChallenges(
        SqlChallengeRepository(session), secret="", active_days=SqlActiveDays(session)
    )
    return await manage.release(code, now)


async def summarize(session: AsyncSession, now: datetime) -> Summary:
    entries = (await session.execute(_ENTRIES)).mappings().all()
    third_days = {}
    for row in entries:
        third_day = local_day(row["entrou_em"], row["fuso"]) + _THIRD_DAY_OFFSET
        if third_day < local_day(now, row["fuso"]):
            third_days[UsuarioId(row["usuario_id"])] = third_day
    returned = 0
    if third_days:
        active = await SqlActiveDays(session).days_by_user(
            list(third_days), min(third_days.values()), max(third_days.values())
        )
        returned = sum(day in active[user] for user, day in third_days.items())
    accepted = (await session.execute(_ACCEPTED)).scalars().all()
    return Summary(
        groups=int((await session.execute(_GROUPS)).scalar_one()),
        people=len(entries),
        eligible_third_day=len(third_days),
        returned_third_day=returned,
        accepted_per_challenge=tuple(int(count) for count in accepted),
        paid_releases=int((await session.execute(_PAID_RELEASES)).scalar_one()),
    )


def format_summary(summary: Summary) -> str:
    accepted = ", ".join(map(str, summary.accepted_per_challenge)) or "nenhum desafio"
    return "\n".join(
        (
            f"Grupos: {summary.groups}",
            f"Pessoas: {summary.people}",
            f"Voltaram no 3º dia: {summary.returned_third_day} de {summary.eligible_third_day}",
            f"Convites aceitos por desafio: {accepted}",
            f"Segundos desafios liberados: {summary.paid_releases}",
        )
    )


def format_charge(charge: Charge) -> str:
    """Sem apelido, e-mail nem id de pessoa ou desafio."""
    paid = "-" if charge.paid_at is None else f"{charge.paid_at:%Y-%m-%d %H:%M} UTC"
    return (
        f"{charge.id} {charge.status.value} R$ {charge.amount_cents / 100:.2f} "
        f"paga em {paid}, id no provedor {charge.external_id}"
    )


async def pending_charges(charging: Charging) -> int:
    charges = await charging.service.pending_review()
    lines = [format_charge(charge) for charge in charges] or ["Nenhuma cobrança pendente."]
    sys.stdout.write("\n".join(lines) + "\n")
    return 0


async def refund(charging: Charging, code: str) -> int:
    charges = await charging.service.find_for_refund(code)
    if not charges:
        sys.stderr.write("Nenhuma cobrança paga com esse código.\n")
        return 1
    if len(charges) > 1:
        lines = [format_charge(charge) for charge in charges]
        sys.stderr.write("Mais de uma cobrança; use o código de uma delas:\n")
        sys.stderr.write("\n".join(lines) + "\n")
        return 1
    try:
        outcome = await charging.service.refund(charges[0])
    except (PaymentUnavailable, PaymentRejected) as error:
        sys.stderr.write(f"O provedor não devolveu ({type(error).__name__}). Tente de novo.\n")
        return 1
    if outcome is RefundOutcome.REFUNDED:
        sys.stdout.write("Cobrança estornada.\n")
        return 0
    if outcome is RefundOutcome.PENDING:
        sys.stdout.write("Devolução pedida; o provedor ainda não confirmou.\n")
        return 0
    sys.stderr.write("Nada a devolver nessa cobrança.\n")
    return 1


async def close_charge(charging: Charging, challenge: Challenge) -> None:
    """Cancela a cobrança aberta do desafio liberado à mão; a conferência repete se falhar."""
    try:
        await charging.service.close_for(challenge.id)
    except (PaymentUnavailable, PaymentRejected):
        sys.stderr.write("A cobrança aberta será cancelada na próxima conferência.\n")


async def _run(command: str, code: str) -> int:
    settings = Settings()
    engine = criar_engine(settings)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    charging = build_charging(settings, sessions, RelogioSistema())
    try:
        if command in ("pendencias", "estornar"):
            if charging is None:
                sys.stderr.write("Sem as credenciais do Mercado Pago.\n")
                return 1
            if command == "pendencias":
                return await pending_charges(charging)
            return await refund(charging, code)
        async with sessions() as session, session.begin():
            if command == "resumo":
                sys.stdout.write(format_summary(await summarize(session, agora_utc())) + "\n")
                return 0
            challenge = await release(session, code, agora_utc())
        # Só depois do commit.
        if challenge is not None and charging is not None:
            await close_charge(charging, challenge)
    finally:
        if charging is not None:
            await charging.client.aclose()
        await engine.dispose()
    if challenge is None:
        sys.stderr.write("Código não encontrado.\n")
        return 1
    sys.stdout.write(
        f"Desafio liberado: {challenge.capacity} vagas, início {challenge.starts_on}.\n"
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tehia.apps.worker.desafios_admin")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("liberar", help="libera 10 vagas").add_argument("code", metavar="código")
    commands.add_parser("resumo", help="contagens do teste")
    commands.add_parser("pendencias", help="cobranças que pedem conferência")
    commands.add_parser("estornar", help="devolve um pagamento").add_argument(
        "code", metavar="código"
    )
    arguments = parser.parse_args(argv)
    return asyncio.run(_run(arguments.command, getattr(arguments, "code", "")))


if __name__ == "__main__":
    sys.exit(main())
