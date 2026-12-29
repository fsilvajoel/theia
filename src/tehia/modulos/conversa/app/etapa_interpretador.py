"""Etapa que interpreta frase livre com IA, atrás de ``conversa_ia_ativa`` (desligada).

Só entra quando nada em aberto espera resposta, depois dos comandos. Em qualquer
falha, demora ou resposta inválida devolve ``None`` e a mensagem segue o caminho sem IA.
Com "nada", responde como mensagem sem tarefa, sem segunda chamada ao modelo.
"""

import asyncio
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import ClassVar, Final, Protocol

from tehia.modulos.conversa.app.etapa_papo import (
    GIVE_UP,
    LIST_GIVE_UP,
    is_greeting,
    is_idle,
    left_the_list,
)
from tehia.modulos.conversa.app.etapas import ConfiguracaoPort, Decisao
from tehia.modulos.conversa.app.interpreter import (
    SCHEMA,
    Action,
    Problem,
    Snapshot,
    build_prompt,
    parse_plan,
)
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import fold
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import IAPort
from tehia.shared.resultado import Ok

FLAG: Final = "conversa_ia_ativa"
ALLOWED_NUMBERS: Final = "conversa_ia_numeros"
TIMEOUT_SECONDS: Final = 3.0
_BAD_DATE: Final = ChaveTexto("conversa.data_passada")
# Confirmações soltas continuam por código.
_SHORT_REPLIES: Final = frozenset({"sim", "nao", "ok", "salvar", "pode salvar", "isso"})
_LIST_FLOWS: Final = frozenset({"concluir", "remover"})


class InterpreterPort(Protocol):
    async def admit(self, contexto: Contexto) -> bool:
        """Falso se a pessoa passou do limite diário de chamadas."""
        ...

    async def snapshot(self, estado: EstadoConversa | None, contexto: Contexto) -> Snapshot: ...

    async def record_call(self, contexto: Contexto, outcome: str, ms: int) -> None:
        """Registra a chamada (custo e limite), nunca o texto."""
        ...

    async def nothing_found(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> list[Acao]:
        """O que a captura responde a uma mensagem sem tarefa, sem chamar a IA."""
        ...

    async def apply(
        self,
        actions: Sequence[Action],
        text: str,
        entrada: MensagemRecebida,
        snapshot: Snapshot,
        contexto: Contexto,
    ) -> list[Acao] | None: ...


def _digits(value: str) -> str:
    return "".join(c for c in value.partition("@")[0] if c.isdigit())


@dataclass(frozen=True, slots=True)
class EtapaInterpretador:
    nome: ClassVar[str] = "interpretador"

    config: ConfiguracaoPort
    ia: IAPort
    port: InterpreterPort
    timeout_s: float = TIMEOUT_SECONDS

    def _released(self, contexto: Contexto) -> bool:
        """Ligada e com o número na lista (``*`` libera todos)."""
        if self.config.get(FLAG) != "true":
            return False
        allowed = [n.strip() for n in (self.config.get(ALLOWED_NUMBERS) or "").split(",")]
        mine = _digits(contexto.usuario.destino)
        return "*" in allowed or any(mine and _digits(n) == mine for n in allowed)

    def _free_text(self, entrada: MensagemRecebida, state: EstadoConversa | None) -> bool:
        text = entrada.texto
        plain = fold(text)
        if entrada.tipo != "texto" or entrada.encaminhada or not any(c.isalpha() for c in text):
            return False
        if is_greeting(text) or plain in GIVE_UP or plain in _SHORT_REPLIES:
            return False
        if state is None or is_idle(state):
            return True
        # Com a lista na tela, "fiz 2" é dela: só o que é outro assunto vai à IA.
        if state.fluxo not in _LIST_FLOWS or plain in LIST_GIVE_UP:
            return False
        return left_the_list(entrada, state)

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida) or not self._released(contexto):
            return None
        if contexto.usuario.status in ("novo", "em_cadastro"):
            return None
        if not self._free_text(entrada, estado) or not await self.port.admit(contexto):
            return None
        snapshot = await self.port.snapshot(estado, contexto)
        prompt = build_prompt(entrada.texto, snapshot, contexto.agora, contexto.usuario.fuso)
        started = time.monotonic()
        plan, outcome = await self._ask(prompt, snapshot, contexto)
        await self.port.record_call(contexto, outcome, round((time.monotonic() - started) * 1000))
        if plan is Problem.BAD_DATE:
            return Decisao(etapa=self.nome, acoes=[EnviarTexto(_BAD_DATE)])
        if plan is Problem.NOTHING:
            missed = await self.port.nothing_found(entrada, estado, contexto)
            return Decisao(etapa=self.nome, acoes=missed)
        if plan is None or isinstance(plan, Problem):
            return None
        actions = await self.port.apply(plan, entrada.texto, entrada, snapshot, contexto)
        return None if actions is None else Decisao(etapa=self.nome, acoes=actions)

    async def _ask(
        self, prompt: str, snapshot: Snapshot, contexto: Contexto
    ) -> tuple[tuple[Action, ...] | Problem | None, str]:
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(self.ia.completar, prompt, SCHEMA), timeout=self.timeout_s
            )
        except TimeoutError:
            return None, "timeout"
        except Exception:
            return None, "erro"
        if not isinstance(result, Ok):
            return None, "erro"
        plan = parse_plan(result.valor, snapshot, contexto.agora)
        return plan, plan.value if isinstance(plan, Problem) else "ok"
