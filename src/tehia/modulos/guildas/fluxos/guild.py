"""Comandos de guilda no WhatsApp; pede o apelido antes de criar ou entrar."""

from collections.abc import Callable, Mapping
from typing import ClassVar, Protocol
from urllib.parse import quote

from tehia.modulos.guildas.casos_de_uso.guilds import (
    GuildService,
    JoinStatus,
    NicknameStatus,
)
from tehia.modulos.guildas.dominio.guild import Guild, clean_guild_name
from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.guilds import parse_guild_command
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Ok, Resultado

RenderText = Callable[[ChaveTexto, Mapping[str, str]], str]

_ASK_NICKNAME = ChaveTexto("guildas.pedir_apelido")
_INVALID_NICKNAME = ChaveTexto("guildas.apelido_invalido")
_TAKEN_NICKNAME = ChaveTexto("guildas.apelido_ocupado")
_TAKEN_NO_SUGGESTION = ChaveTexto("guildas.apelido_ocupado_sem_sugestao")
_CANCELLED = ChaveTexto("guildas.cancelado")
_ASK_NAME = ChaveTexto("guildas.pedir_nome")
_CREATED = ChaveTexto("guildas.criada")
_INVITE = ChaveTexto("guildas.convite")
_INVITE_LINK = ChaveTexto("guildas.convite_com_link")
_PAGE = ChaveTexto("guildas.pagina_link")
_LIMIT = ChaveTexto("guildas.limite_pessoa")
_UNKNOWN_CODE = ChaveTexto("guildas.codigo_desconhecido")
_ALREADY = ChaveTexto("guildas.ja_participa")
_FULL = ChaveTexto("guildas.cheia")
_JOINED = ChaveTexto("guildas.entrou")
_NONE = ChaveTexto("guildas.sem_guilda")
_WHICH = ChaveTexto("guildas.qual_sair")
_LEFT = ChaveTexto("guildas.saiu")
_RANKING = ChaveTexto("guildas.ranking")
_LINE = ChaveTexto("guildas.linha")
_LINE_ONE_DAY = ChaveTexto("guildas.linha_um_dia")

_CANCEL_WORDS = frozenset({"cancelar", "cancela"})
_ARGUMENT_MAXIMUM = 200  # limite de texto no estado da conversa


class Config(Protocol):
    def get(self, chave: str) -> str | None: ...


class FluxoGuilda(FluxoPorPassos):
    nome: ClassVar[str] = "guilda"
    passos: ClassVar[Mapping[str, str]] = {"apelido": "_nickname_step"}

    def __init__(self, guilds: GuildService, config: Config, render: RenderText) -> None:
        self._guilds = guilds
        self._config = config
        self._render = render

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        command = parse_guild_command(_text(entrada))
        if command is None:
            return Ok([EnviarTexto(ChaveTexto("geral.nao_entendi"))])
        user = contexto.usuario.id
        if command.action == "ranking":
            return Ok(await self._ranking(contexto))
        if command.action == "leave":
            return Ok(await self._leave(command.argument, contexto))
        argument = command.argument
        if command.action == "create":
            name = clean_guild_name(argument)
            if name is None:
                return Ok([EnviarTexto(_ASK_NAME)])
            argument = name
        if await self._guilds.nickname_of(user) is None:
            data = {"acao": command.action, "argumento": argument[:_ARGUMENT_MAXIMUM]}
            return Ok([self.salvar("apelido", data), EnviarTexto(_ASK_NICKNAME)])
        return Ok(await self._finish(command.action, argument, contexto))

    async def _nickname_step(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        nickname = _text(entrada).strip()
        if nickname.lower() in _CANCEL_WORDS:
            return Ok([LimparEstado(), EnviarTexto(_CANCELLED)])
        result = await self._guilds.choose_nickname(contexto.usuario.id, nickname, contexto.agora)
        if result.status is NicknameStatus.INVALID:
            return Ok([EnviarTexto(_INVALID_NICKNAME)])
        if result.status is NicknameStatus.TAKEN:
            if result.suggestion is None:
                return Ok([EnviarTexto(_TAKEN_NO_SUGGESTION)])
            return Ok([EnviarTexto(_TAKEN_NICKNAME, {"sugestao": result.suggestion})])
        action = str(estado.dados.get("acao"))
        argument = str(estado.dados.get("argumento"))
        return Ok([LimparEstado(), *await self._finish(action, argument, contexto)])

    async def _finish(self, action: str, argument: str, contexto: Contexto) -> list[Acao]:
        if action == "create":
            return await self._create(argument, contexto)
        return await self._join(argument, contexto)

    async def _create(self, name: str, contexto: Contexto) -> list[Acao]:
        guild = await self._guilds.create(contexto.usuario.id, name, contexto.agora)
        if guild is None:
            return [EnviarTexto(_LIMIT)]
        invite = self._invite(guild)
        variables = {
            "nome": guild.name,
            "codigo": guild.code,
            "convite": invite,
            "link": f"https://wa.me/?text={quote(invite, safe='')}",
        }
        return [EnviarTexto(_CREATED, variables), *self._page(guild)]

    def _invite(self, guild: Guild) -> str:
        number = self._config.get("numero_tehia")
        if number is None:
            return self._render(_INVITE, {"nome": guild.name, "codigo": guild.code})
        command = quote(f"ENTRAR {guild.code}", safe="")
        link = f"https://wa.me/{number}?text={command}"
        return self._render(_INVITE_LINK, {"nome": guild.name, "link": link})

    def _page(self, guild: Guild) -> list[Acao]:
        base = self._config.get("url_publica")
        if base is None:
            return []
        return [EnviarTexto(_PAGE, {"link": f"{base}/g/{guild.token}"})]

    async def _join(self, code: str, contexto: Contexto) -> list[Acao]:
        result = await self._guilds.join(contexto.usuario.id, code, contexto.agora)
        if result.guild is None:
            return [EnviarTexto(_UNKNOWN_CODE)]
        replies = {
            JoinStatus.JOINED: _JOINED,
            JoinStatus.ALREADY_MEMBER: _ALREADY,
            JoinStatus.GUILD_FULL: _FULL,
            JoinStatus.TOO_MANY: _LIMIT,
        }
        return [EnviarTexto(replies[result.status], {"nome": result.guild.name})]

    async def _leave(self, code: str, contexto: Contexto) -> list[Acao]:
        mine = await self._guilds.guilds_of(contexto.usuario.id)
        if not mine:
            return [EnviarTexto(_NONE)]
        chosen = [guild for guild in mine if guild.code == code] if code else mine
        if len(chosen) != 1:
            options = "\n".join(f"SAIR {guild.code} ({guild.name})" for guild in mine)
            return [EnviarTexto(_WHICH, {"opcoes": options})]
        await self._guilds.leave(contexto.usuario.id, chosen[0])
        return [EnviarTexto(_LEFT, {"nome": chosen[0].name})]

    async def _ranking(self, contexto: Contexto) -> list[Acao]:
        mine = await self._guilds.guilds_of(contexto.usuario.id)
        if not mine:
            return [EnviarTexto(_NONE)]
        actions: list[Acao] = []
        for guild in mine:
            ranking = await self._guilds.ranking(guild, contexto.agora)
            lines = "\n".join(
                self._render(
                    _LINE_ONE_DAY if entry.days_on_goal == 1 else _LINE,
                    {
                        "posicao": str(position),
                        "apelido": entry.nickname,
                        "dias": str(entry.days_on_goal),
                        "percentual": str(entry.percent),
                    },
                )
                for position, entry in enumerate(ranking.entries, start=1)
            )
            actions.append(EnviarTexto(_RANKING, {"nome": guild.name, "linhas": lines}))
            actions.extend(self._page(guild))
        return actions


def _text(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida | RespostaOpcao):
        return entrada.texto
    return ""
