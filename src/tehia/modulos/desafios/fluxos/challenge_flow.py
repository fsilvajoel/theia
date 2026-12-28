"""DESAFIO no WhatsApp: resumo curto do grupo e marcação do dia de hoje.

Só o número ou o rótulo de uma pergunta aberta chegam aos passos: o estado é passivo, então
texto livre nunca marca nada nem é engolido.
"""

from collections import Counter
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import ClassVar, Final, Protocol
from uuid import uuid4
from zoneinfo import ZoneInfo

from tehia.modulos.desafios.casos_de_uso.participate import MarkStatus, Participation
from tehia.modulos.desafios.casos_de_uso.view import ChallengeCard, ChallengeView, ViewChallenges
from tehia.modulos.desafios.dominio.challenge import (
    ChallengeId,
    Phase,
    local_day,
    room_url,
)
from tehia.modulos.desafios.providers.repository import ChallengeRepository
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    Perguntar,
    RegistrarEvento,
    SalvarEstado,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import PASSIVE, EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import PerguntaId, UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.dias_ativos import ActiveDaysPort
from tehia.shared.resultado import Ok, Resultado

RenderText = Callable[[ChaveTexto, Mapping[str, str]], str]
# Trava a linha da conta até o commit (contra o APAGAR); ``False`` se ela não existe mais.
LockAccount = Callable[[UsuarioId], Awaitable[bool]]

_PREFIX: Final = "desafios.whatsapp."
_VALIDITY: Final = timedelta(hours=1)
_MAX_OPTIONS: Final = 4
_ACTIVE: Final = (Phase.OPEN, Phase.RUNNING)


@dataclass(frozen=True, slots=True)
class ChallengeAccess:
    """O que o comando precisa dos desafios, tudo sobre a mesma transação do job."""

    repository: ChallengeRepository
    active_days: ActiveDaysPort
    lock_account: LockAccount


class Config(Protocol):
    """Leitura de configuração que o fluxo usa."""

    def get(self, chave: str) -> str | None: ...


class FluxoDesafio(FluxoPorPassos):
    nome: ClassVar[str] = "desafio"
    passos: ClassVar[Mapping[str, str]] = {"escolha": "_chosen", "oferta": "_offered"}

    def __init__(self, access: ChallengeAccess, config: Config, render: RenderText) -> None:
        self._access = access
        self._config = config
        self._render = render
        self._view = ViewChallenges(access.repository, access.active_days)
        # O segredo só serve a convites, e o WhatsApp não convida nem aceita convite.
        self._participation = Participation(access.repository, "", access.active_days)

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        # Resposta sem o estado dela (outro fluxo passou por cima) ou com a flag desligada.
        if self._off() or isinstance(entrada, RespostaOpcao):
            return Ok([self._say("mudou")])
        if not isinstance(entrada, MensagemRecebida):
            return Ok([])
        if not await self._access.lock_account(contexto.usuario.id):
            return Ok([])
        cards = await self._active(contexto)
        if not cards:
            return Ok([self._say("sem_desafio", {"link": self._link()})])
        if len(cards) == 1:
            card, label = cards[0]
            return Ok(await self._show(card.id, label, contexto))
        return Ok(self._ask_which(cards, contexto))

    async def _chosen(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        choice = _option(entrada)
        if self._off() or choice is None:
            return Ok([self._say("mudou"), LimparEstado()])
        if not await self._access.lock_account(contexto.usuario.id):
            return Ok([])
        wanted = estado.dados.get(f"d{choice}")
        if wanted is None:
            # A opção depois do último desafio é a "Ver na web".
            return Ok([self._say("web", {"link": self._link()}), LimparEstado()])
        for card, label in await self._active(contexto):
            if str(card.id) == wanted:
                actions = await self._show(card.id, label, contexto)
                if not any(isinstance(action, Perguntar) for action in actions):
                    actions.append(LimparEstado())
                return Ok(actions)
        return Ok([self._say("mudou"), LimparEstado()])

    async def _offered(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        choice = _option(entrada)
        if self._off() or choice is None:
            return Ok([self._say("mudou"), LimparEstado()])
        if choice != 1:
            return Ok([self._say("agora_nao"), LimparEstado()])
        if not await self._access.lock_account(contexto.usuario.id):
            return Ok([])
        for card, label in await self._active(contexto):
            if str(card.id) == estado.dados.get("d1"):
                return Ok([*await self._mark(card.id, label, contexto), LimparEstado()])
        return Ok([self._say("mudou"), LimparEstado()])

    def _off(self) -> bool:
        return self._config.get("desafios_ativos") != "true"

    async def _active(self, contexto: Contexto) -> list[tuple[ChallengeCard, str]]:
        """Desafios em andamento, do que termina antes ao que termina depois, com o nome."""
        cards = [
            card
            for card in await self._view.mine(contexto.usuario.id, contexto.agora)
            if card.phase in _ACTIVE
        ]
        cards.sort(key=lambda c: (_last_day(c), c.starts_on, str(c.id)))
        return list(zip(cards, self._labels(cards), strict=True))

    def _labels(self, cards: Sequence[ChallengeCard]) -> list[str]:
        """Nome de cada desafio; nomes iguais ganham a data final."""
        names = [
            self._text(
                "nome",
                {
                    "assunto": self._text(f"assunto_{card.topic.value}"),
                    "apelido": card.owner_nickname,
                    "dias": str(card.duration),
                },
            )
            for card in cards
        ]
        repeated = Counter(names)
        return [
            self._text("nome_ate", {"nome": name, "data": f"{_last_day(card):%d/%m}"})
            if repeated[name] > 1
            else name
            for card, name in zip(cards, names, strict=True)
        ]

    def _ask_which(
        self, cards: Sequence[tuple[ChallengeCard, str]], contexto: Contexto
    ) -> list[Acao]:
        crowded = len(cards) > _MAX_OPTIONS
        shown = cards[: _MAX_OPTIONS - 1] if crowded else cards
        listing = "\n".join(f"{i}. {label}" for i, (_, label) in enumerate(shown, start=1))
        options = [f"desafio_{i}" for i in range(1, len(shown) + 1)]
        if crowded:
            options.append("ver_na_web")
        return [
            self._remember("escolha", [card.id for card, _ in shown]),
            self._ask("qual_mais" if crowded else "qual", options, {"lista": listing}, contexto),
        ]

    async def _show(self, challenge_id: ChallengeId, label: str, contexto: Contexto) -> list[Acao]:
        view = await self._view.details(contexto.usuario.id, challenge_id, contexto.agora)
        if view is None:
            return [self._say("mudou")]
        summary = {"resumo": self._summary(view, label), "sala": self._room_line(view)}
        if view.card.marked_today:
            return [self._say("ja_marcado", summary)]
        if not view.card.starts_on <= view.today <= _last_day(view.card):
            return [self._say("resumo_sem_marcar", summary)]
        # O estado vai antes: registrar a pergunta confirma os dois juntos.
        return [
            self._remember("oferta", [challenge_id]),
            self._ask("oferta", ["marcar", "agora_nao"], summary, contexto),
        ]

    def _remember(self, step: str, challenges: Sequence[ChallengeId]) -> SalvarEstado:
        """Guarda quais desafios a pergunta ofereceu, sem prender o texto livre."""
        data: dict[str, str | bool] = {PASSIVE: True}
        data.update({f"d{i}": str(wanted) for i, wanted in enumerate(challenges, start=1)})
        return self.salvar(step, data)

    async def _mark(self, challenge_id: ChallengeId, label: str, contexto: Contexto) -> list[Acao]:
        user = contexto.usuario
        # Fila entre pedidos da pessoa, como na web.
        await self._access.repository.lock_user(user.id)
        today = local_day(contexto.agora, user.fuso)
        status = await self._participation.mark(
            user.id, user.fuso, challenge_id, today, contexto.agora
        )
        if status not in (MarkStatus.DONE, MarkStatus.UNCHANGED):
            return [self._say("mudou")]
        view = await self._view.details(user.id, challenge_id, contexto.agora)
        if view is None:
            return [self._say("mudou")]
        summary = {"resumo": self._summary(view, label), "sala": self._room_line(view)}
        if status is MarkStatus.UNCHANGED:
            return [self._say("ja_marcado", summary)]
        topic = {"assunto": view.card.topic.value}
        return [
            self._say("marcado", summary),
            RegistrarEvento(TipoEvento("desafio.marcado"), topic),
        ]

    def _room_line(self, view: ChallengeView) -> str:
        """Última linha com o link da sessão; vazia sem salas ou fora do período."""
        if self._config.get("salas_ativas") != "true" or view.card.phase not in _ACTIVE:
            return ""
        link = room_url(self._link(), view.card.id)
        return "\n" + self._text("sala", {"link": link})

    def _summary(self, view: ChallengeView, label: str) -> str:
        """Nome, dia, total do grupo se visível e só a linha da própria pessoa."""
        card = view.card
        lines = [label, self._text("dia", {"dia": str(card.day), "duracao": str(card.duration)})]
        if view.group_total is not None and view.group_goal is not None:
            group = {"total": str(view.group_total), "meta": str(view.group_goal)}
            lines.append(self._text("grupo", group))
        position = next((row.position for row in view.board if row.is_me), None)
        key = "voce_um" if view.points == 1 else "voce"
        if position is not None:
            key = f"{key}_posicao"
        own = {"pontos": str(view.points), "posicao": str(position)}
        lines.append(self._text(key, own))
        if view.turma is not None:
            mine = next(row for row in view.turma.board if row.is_me)
            turma = {"rodadas": str(view.turma.rounds), "dias": str(mine.points)}
            lines.append(self._text("turma_um" if mine.points == 1 else "turma", turma))
        return "\n".join(lines)

    def _ask(
        self,
        key: str,
        options: Sequence[str],
        variables: Mapping[str, str],
        contexto: Contexto,
    ) -> Perguntar:
        return Perguntar(
            pergunta_id=PerguntaId(uuid4()),
            fluxo=self.nome,
            chave=ChaveTexto(f"{_PREFIX}{key}"),
            opcoes=tuple(ChaveTexto(f"{_PREFIX}opcao_{option}") for option in options),
            expira_em=_expiry(contexto.agora, contexto.usuario.fuso),
            variaveis=variables,
        )

    def _say(self, key: str, variables: Mapping[str, str] | None = None) -> EnviarTexto:
        return EnviarTexto(ChaveTexto(f"{_PREFIX}{key}"), variables or {})

    def _text(self, key: str, variables: Mapping[str, str] | None = None) -> str:
        return self._render(ChaveTexto(f"{_PREFIX}{key}"), variables or {})

    def _link(self) -> str:
        return self._config.get("web_url_base") or ""


def _option(entrada: Entrada) -> int | None:
    """Número (a partir de 1) da opção escolhida."""
    if isinstance(entrada, RespostaOpcao) and entrada.opcao_id.isdigit():
        return int(entrada.opcao_id)
    return None


def _last_day(card: ChallengeCard) -> date:
    return card.starts_on + timedelta(days=card.duration - 1)


def _expiry(now: datetime, timezone: str) -> datetime:
    """Uma hora, sem passar da meia-noite local: a oferta de marcar é só para hoje."""
    zone = ZoneInfo(timezone)
    tomorrow = local_day(now, timezone) + timedelta(days=1)
    return min(now + _VALIDITY, datetime.combine(tomorrow, time(), tzinfo=zone))
