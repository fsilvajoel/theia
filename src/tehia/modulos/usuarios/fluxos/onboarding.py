import re
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, time, timedelta
from typing import ClassVar, Final

from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.turmas import ReservarVaga, SituacaoVaga
from tehia.shared.resultado import Err, Ok, Resultado

ConcluirOnboarding = Callable[
    [UsuarioId, str, time, datetime], Awaitable[Resultado[None, list[Erro]]]
]

# Recebe o convidado, o código e o momento; código desconhecido é ignorado.
RecordInviteEntry = Callable[[UsuarioId, str, datetime], Awaitable[bool]]

_AVISO = ChaveTexto("onboarding.aviso_prototipo")
_PERGUNTA = ChaveTexto("onboarding.pergunta_consentimento")
_ACEITO = ChaveTexto("onboarding.opcao_aceito")
_NAO_ACEITO = ChaveTexto("onboarding.opcao_nao_aceito")
_ENCERRADO = ChaveTexto("onboarding.encerrado_sem_consentimento")
_PEDIR_NOME = ChaveTexto("onboarding.pedir_nome")
_PEDIR_HORARIO = ChaveTexto("onboarding.pedir_horario")
_HORARIO_INVALIDO = ChaveTexto("onboarding.horario_invalido")
_CONCLUIDO = ChaveTexto("onboarding.concluido")
_EVENTO_CONCLUIDO = TipoEvento("onboarding.concluido")
_SEM_VAGA: Final = {
    SituacaoVaga.FILA_DE_ESPERA: ChaveTexto("onboarding.turma_lotada"),
    SituacaoVaga.AMANHA: ChaveTexto("onboarding.comeca_amanha"),
}

_VALIDADE_PERGUNTA: Final = timedelta(hours=24)
_NOME_MAXIMO: Final = 60
_HORARIO_PADRAO: Final = time(8, 0)
_PALAVRAS_PADRAO: Final = frozenset({"pular", "padrao", "padrão"})
_INVITE_COMMAND: Final = re.compile(r"entrar\s+([a-z0-9]{6})[.!]*", re.IGNORECASE)
_PADRAO_HORARIO: Final = re.compile(r"(\d{1,2})(?:\s*(?::|h)\s*(\d{2})?)?")


async def _ignore_invite(invited_id: UsuarioId, code: str, now: datetime) -> bool:
    return False


class FluxoOnboarding(FluxoPorPassos):
    """Primeiro contato: aviso de protótipo, consentimento, nome e check-in.

    Nada é gravado antes do aceite; no aceite a vaga na turma é reservada
    (ou a pessoa vai para a fila, ou fica para o dia seguinte) e, se ela chegou
    por ``ENTRAR <codigo>``, quem convidou é registrado. O nome fica só
    no estado da conversa até a conclusão, quando o caso de uso do módulo grava tudo.
    """

    nome: ClassVar[str] = "onboarding"
    passos: ClassVar[Mapping[str, str]] = {
        "consentimento": "_passo_consentimento",
        "nome": "_passo_nome",
        "horario": "_passo_horario",
    }

    def __init__(
        self,
        concluir: ConcluirOnboarding,
        reservar_vaga: ReservarVaga,
        record_invite: RecordInviteEntry = _ignore_invite,
    ) -> None:
        self._concluir = concluir
        self._reservar_vaga = reservar_vaga
        self._record_invite = record_invite

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        return Ok(
            [EnviarTexto(_AVISO), *self._pedir_consentimento(contexto, _invite_code(entrada))]
        )

    def _pedir_consentimento(self, contexto: Contexto, invite: str | None) -> list[Acao]:
        return [
            self.perguntar(_PERGUNTA, (_ACEITO, _NAO_ACEITO), contexto, _VALIDADE_PERGUNTA),
            self.salvar("consentimento", {} if invite is None else {"convite": invite}),
        ]

    async def _passo_consentimento(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        escolha = _escolha(entrada)
        saved = estado.dados.get("convite")
        invite = _invite_code(entrada) or (saved if isinstance(saved, str) else None)
        if escolha == "1":
            vaga = await self._reservar_vaga(contexto.usuario.id)
            if isinstance(vaga, Err):
                return vaga
            if invite is not None:
                await self._record_invite(contexto.usuario.id, invite, contexto.agora)
            aviso = _SEM_VAGA.get(vaga.valor)
            if aviso is not None:
                return Ok([EnviarTexto(aviso), LimparEstado()])
            return Ok([EnviarTexto(_PEDIR_NOME), self.salvar("nome", {})])
        if escolha == "2":
            return Ok([EnviarTexto(_ENCERRADO), LimparEstado()])
        return Ok(self._pedir_consentimento(contexto, invite))

    async def _passo_nome(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = _texto(entrada)[:_NOME_MAXIMO].strip()
        if not texto:
            return Ok([EnviarTexto(_PEDIR_NOME), self.salvar("nome", {})])
        return Ok(
            [
                EnviarTexto(_PEDIR_HORARIO),
                self.salvar("horario", {"nome": texto, "tentativas": 0}),
            ]
        )

    async def _passo_horario(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        nome = estado.dados.get("nome")
        tentativas = estado.dados.get("tentativas")
        if not isinstance(nome, str) or not nome:
            return Ok([EnviarTexto(_PEDIR_NOME), self.salvar("nome", {})])
        texto = _texto(entrada).strip().lower()
        padrao = texto in _PALAVRAS_PADRAO
        horario = _HORARIO_PADRAO if padrao else _ler_horario(texto)
        if horario is None:
            if tentativas == 0:
                return Ok(
                    [
                        EnviarTexto(_HORARIO_INVALIDO),
                        self.salvar("horario", {"nome": nome, "tentativas": 1}),
                    ]
                )
            horario = _HORARIO_PADRAO
            padrao = True
        resultado = await self._concluir(contexto.usuario.id, nome, horario, contexto.agora)
        if isinstance(resultado, Err):
            return resultado
        return Ok(
            [
                EnviarTexto(_CONCLUIDO),
                RegistrarEvento(_EVENTO_CONCLUIDO, {"checkin_padrao": padrao}),
                LimparEstado(),
            ]
        )


def _invite_code(entrada: Entrada) -> str | None:
    found = _INVITE_COMMAND.fullmatch(_texto(entrada).strip())
    return None if found is None else found.group(1).upper()


def _texto(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida):
        return entrada.texto
    if isinstance(entrada, RespostaOpcao):
        return entrada.texto
    return ""


def _escolha(entrada: Entrada) -> str | None:
    if isinstance(entrada, RespostaOpcao):
        candidatos: tuple[str, ...] = (entrada.opcao_id.strip(), entrada.texto.strip())
    elif isinstance(entrada, MensagemRecebida):
        candidatos = (entrada.texto.strip(),)
    else:
        return None
    for candidato in candidatos:
        if candidato in {"1", "2"}:
            return candidato
    return None


def _ler_horario(texto: str) -> time | None:
    achado = _PADRAO_HORARIO.fullmatch(texto)
    if achado is None:
        return None
    hora = int(achado.group(1))
    minuto = int(achado.group(2)) if achado.group(2) else 0
    if hora > 23 or minuto > 59:
        return None
    return time(hora, minuto)
