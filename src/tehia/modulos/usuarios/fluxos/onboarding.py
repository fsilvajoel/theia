import re
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, time, timedelta
from typing import ClassVar, Final

from tehia.modulos.usuarios.usuario.dominio import DEFAULT_CHECKIN_TIME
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
from tehia.shared.conversa.guilds import parse_guild_command
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.turmas import ReservarVaga, SituacaoVaga
from tehia.shared.resultado import Err, Ok, Resultado

ConcluirOnboarding = Callable[
    [UsuarioId, str, time, datetime], Awaitable[Resultado[None, list[Erro]]]
]

# Grava o aceite (momento e versão do termo).
RecordConsent = Callable[[UsuarioId, datetime], Awaitable[Resultado[None, list[Erro]]]]

# Recebe o convidado, o código e o momento; código desconhecido é ignorado.
RecordInviteEntry = Callable[[UsuarioId, str, datetime], Awaitable[bool]]

# Recebe o código de guilda de quem veio pelo link; devolve as ações para depois do cadastro.
JoinGuildAfterSignup = Callable[[str, Contexto], Awaitable[list[Acao]]]

# A pergunta do resumo do fim do dia, se ainda couber a quem acabou de se cadastrar.
AskSummary = Callable[[UsuarioId, datetime], Awaitable[list[Acao]]]

_AVISO = ChaveTexto("onboarding.aviso_prototipo")
_NOTICE_WITH_ACCOUNT_LINK = ChaveTexto("onboarding.aviso_com_conta_web")
_PERGUNTA = ChaveTexto("onboarding.pergunta_consentimento")
_TERMS_LINK = ChaveTexto("onboarding.link_termo")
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
_PALAVRAS_PADRAO: Final = frozenset({"pular", "padrao", "padrão"})
_INVITE_COMMAND: Final = re.compile(r"entrar\s+([a-z0-9]{6})[.!]*", re.IGNORECASE)
_PADRAO_HORARIO: Final = re.compile(r"(\d{1,2})(?:\s*(?::|h)\s*(\d{2})?)?")


async def _ignore_invite(invited_id: UsuarioId, code: str, now: datetime) -> bool:
    return False


async def _ignore_guild(code: str, context: Contexto) -> list[Acao]:
    return []


async def _ask_nothing(user_id: UsuarioId, now: datetime) -> list[Acao]:
    return []


class FluxoOnboarding(FluxoPorPassos):
    """Primeiro contato: aviso de protótipo, consentimento, nome e check-in.

    Com o endereço do portal configurado, todo pedido de aceite é precedido do link do termo
    (em mensagem à parte: no título de enquete o link não é clicável). Com ``offer_account_link``
    e o endereço do portal, o aviso diz como ligar uma conta que já existe na web.

    Antes do aceite só existe a linha do número (criada pela identidade). No aceite são
    gravados o momento e a versão do termo e a vaga na turma é reservada
    (ou a pessoa vai para a fila, ou fica para o dia seguinte) e, se ela chegou
    por ``ENTRAR <codigo>``, quem convidou é registrado; se o código é de guilda,
    a entrada nela acontece ao concluir. O nome fica só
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
        record_consent: RecordConsent,
        record_invite: RecordInviteEntry = _ignore_invite,
        join_guild: JoinGuildAfterSignup = _ignore_guild,
        web_url_base: str | None = None,
        ask_summary: AskSummary = _ask_nothing,
        offer_account_link: bool = False,
    ) -> None:
        self._concluir = concluir
        self._reservar_vaga = reservar_vaga
        self._record_consent = record_consent
        self._record_invite = record_invite
        self._join_guild = join_guild
        self._ask_summary = ask_summary
        self._terms_url = None if web_url_base is None else f"{web_url_base}/termo"
        self._account_url = (
            f"{web_url_base}/conta" if offer_account_link and web_url_base is not None else None
        )

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        codes = _codes(entrada, {})
        notice = (
            EnviarTexto(_AVISO)
            if self._account_url is None
            else EnviarTexto(_NOTICE_WITH_ACCOUNT_LINK, {"link": self._account_url})
        )
        return Ok([notice, *self._pedir_consentimento(contexto, codes)])

    def _pedir_consentimento(self, contexto: Contexto, codes: dict[str, str]) -> list[Acao]:
        link: list[Acao] = []
        if self._terms_url is not None:
            link = [EnviarTexto(_TERMS_LINK, {"link": self._terms_url})]
        return [
            *link,
            self.perguntar(_PERGUNTA, (_ACEITO, _NAO_ACEITO), contexto, _VALIDADE_PERGUNTA),
            self.salvar("consentimento", {**codes}),
        ]

    async def _passo_consentimento(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        escolha = _escolha(entrada)
        codes = _codes(entrada, estado.dados)
        invite = codes.get("convite")
        if escolha == "1":
            consent = await self._record_consent(contexto.usuario.id, contexto.agora)
            if isinstance(consent, Err):
                return consent
            vaga = await self._reservar_vaga(contexto.usuario.id)
            if isinstance(vaga, Err):
                return vaga
            if invite is not None:
                await self._record_invite(contexto.usuario.id, invite, contexto.agora)
            aviso = _SEM_VAGA.get(vaga.valor)
            if aviso is not None:
                return Ok([EnviarTexto(aviso), LimparEstado()])
            return Ok([EnviarTexto(_PEDIR_NOME), self.salvar("nome", {**_guild(codes)})])
        if escolha == "2":
            return Ok([EnviarTexto(_ENCERRADO), LimparEstado()])
        return Ok(self._pedir_consentimento(contexto, codes))

    async def _passo_nome(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = _texto(entrada)[:_NOME_MAXIMO].strip()
        if not texto:
            return Ok([EnviarTexto(_PEDIR_NOME), self.salvar("nome", {**_guild(estado.dados)})])
        return Ok(
            [
                EnviarTexto(_PEDIR_HORARIO),
                self.salvar("horario", {"nome": texto, "tentativas": 0, **_guild(estado.dados)}),
            ]
        )

    async def _passo_horario(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        nome = estado.dados.get("nome")
        tentativas = estado.dados.get("tentativas")
        if not isinstance(nome, str) or not nome:
            return Ok([EnviarTexto(_PEDIR_NOME), self.salvar("nome", {**_guild(estado.dados)})])
        texto = _texto(entrada).strip().lower()
        padrao = texto in _PALAVRAS_PADRAO
        horario = DEFAULT_CHECKIN_TIME if padrao else _ler_horario(texto)
        if horario is None:
            if tentativas == 0:
                return Ok(
                    [
                        EnviarTexto(_HORARIO_INVALIDO),
                        self.salvar(
                            "horario", {"nome": nome, "tentativas": 1, **_guild(estado.dados)}
                        ),
                    ]
                )
            horario = DEFAULT_CHECKIN_TIME
            padrao = True
        resultado = await self._concluir(contexto.usuario.id, nome, horario, contexto.agora)
        if isinstance(resultado, Err):
            return resultado
        code = _guild(estado.dados).get("guilda")
        after = [] if code is None else await self._join_guild(code, contexto)
        # Só informa: não espera resposta, para não prender a primeira tarefa.
        question = await self._ask_summary(contexto.usuario.id, contexto.agora)
        # O estado do apelido, se houver, precisa vir depois de limpar o do cadastro.
        return Ok(
            [
                EnviarTexto(_CONCLUIDO),
                *question,
                RegistrarEvento(_EVENTO_CONCLUIDO, {"checkin_padrao": padrao}),
                LimparEstado(),
                *after,
            ]
        )


def _guild(data: Mapping[str, object]) -> dict[str, str]:
    code = data.get("guilda")
    return {"guilda": code} if isinstance(code, str) else {}


def _codes(entrada: Entrada, saved: Mapping[str, object]) -> dict[str, str]:
    """Códigos de convite (6) e de guilda (8) já guardados ou vindos nesta mensagem."""
    codes = {
        key: value for key in ("convite", "guilda") if isinstance(value := saved.get(key), str)
    }
    invite = _invite_code(entrada)
    if invite is not None:
        codes["convite"] = invite
    command = parse_guild_command(_texto(entrada))
    if command is not None and command.action == "join":
        codes["guilda"] = command.argument
    return codes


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
