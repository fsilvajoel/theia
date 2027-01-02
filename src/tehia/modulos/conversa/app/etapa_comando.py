"""Etapa 2 do roteador: comandos de mensagem inteira (APAGAR, VOLTAR, AJUDA, DESAFIO e outros)."""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import ClassVar, Final, Protocol, runtime_checkable

from tehia.modulos.conversa.app.etapas import ConfiguracaoPort, Decisao, _iniciar, _tratar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.done_command import parse_done
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.goal_command import parse_goal_command
from tehia.shared.conversa.guilds import parse_guild_command
from tehia.shared.conversa.nudge import is_send_for_me
from tehia.shared.conversa.query_command import parse_query
from tehia.shared.conversa.remove_command import parse_remove, parse_remove_numbers
from tehia.shared.conversa.summary_command import parse_summary_command
from tehia.shared.conversa.whatsapp_link import LINK_FLOW, parse_link_command
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.resumo import summary_active

# Tabela padrão (palavra normalizada -> nome do fluxo) para a composição passar ao registro.
COMANDOS_PADRAO: Final[Mapping[str, str]] = MappingProxyType(
    {
        "apagar": "apagar",
        "pausar": "pausar",
        "parar": "pausar",
        "voltar": "voltar",
        "ajuda": "ajuda",
        "peso": "peso",
        "fiz": "concluir",
        "feito": "concluir",
        "concluir": "concluir",
        "conclui": "concluir",
        "meta": "meta",
        "progresso": "progresso",
        "cutucar": "cutucada",
        "cutucar alguem": "cutucada",
        "convidar": "cutucada",
        "convidar alguem": "cutucada",
        "incentivar": "cutucada",
        "incentivar amigo": "cutucada",
        "incentivar um amigo": "cutucada",
        "card": "card",
        "meu card": "card",
        "sem bateria": "bateria_revogar",
        "parar bateria": "bateria_revogar",
        "muse": "muse",
        "muse sair": "muse_sair",
        "desafio": "desafio",
        "desafios": "desafio",
        "sem resumo": "resumo_desligar",
        "com resumo": "resumo_ligar",
        **dict.fromkeys(
            (
                "lista",
                "listar",
                "minha lista",
                "minhas tarefas",
                "tarefas",
                "ver tarefas",
                "pendentes",
                "quais minhas tarefas",
                "quais sao minhas tarefas",
                "o que tenho",
                "o que tenho hoje",
                "o que tenho pra hoje",
                "o que tenho para hoje",
                "o que eu tenho hoje",
                "o que eu tenho pra hoje",
                "o que eu tenho para hoje",
                "o que tem pra hoje",
                "o que tem para hoje",
                "o que preciso fazer",
                "o que preciso fazer hoje",
                "o que falta",
                "tem algo atrasado",
            ),
            "listar",
        ),
        **dict.fromkeys(
            ("desfaz", "desfazer", "desfaca", "desfaz isso", "desfaz ai", "volta atras"),
            "desfazer",
        ),
        **dict.fromkeys(
            (
                "menu",
                "comandos",
                "o que voce faz",
                "o que voce pode fazer",
                "o que voce sabe fazer",
                "como funciona",
            ),
            "ajuda",
        ),
    }
)

_VOLTAR: Final = "voltar"
_CUTUCADA: Final = "cutucada"
_CONCLUIR: Final = "concluir"
# Fluxos que só fazem sentido para quem já se cadastrou.
_AFTER_SIGNUP: Final = frozenset({"listar", "desfazer"})
_REMOVE: Final = "remover"
# Fluxos cujo estado guarda uma lista de tarefas numerada na tela.
_NUMBERED_LISTS: Final = frozenset({_CONCLUIR, _REMOVE})
_GUILDA: Final = "guilda"
# Pedidos sem fluxo: recebem só um texto, sem mexer em nada.
_QUERY_REPLIES: Final[Mapping[str, str]] = MappingProxyType(
    {"clear_all": "conversa.limpar_tudo", "complaint": "conversa.reclamacao"}
)
# Comandos que só existem com a chave ligada: nome do fluxo -> chave.
_CHAVE_DO_COMANDO: Final[Mapping[str, str]] = MappingProxyType(
    {
        _CUTUCADA: "cutucada_ativa",
        "card": "cards_ativos",
        _GUILDA: "guildas_ativas",
        "muse": "muse_ativo",
        "desafio": "desafios_ativos",
        "progresso": "jogo_unico_ativo",
        "resumo_desligar": "jogo_unico_ativo",
        "resumo_ligar": "jogo_unico_ativo",
    }
)
_ESPACOS: Final = re.compile(r"\s+")
_PONTUACAO_BORDA: Final = " .,!?;:¿¡"


def normalizar_texto(texto: str) -> str:
    """Minúsculas, sem acento e com espaços colapsados."""
    sem_acento = "".join(
        c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c)
    )
    return _ESPACOS.sub(" ", sem_acento.casefold()).strip()


def normalizar_comando(texto: str) -> str:
    """Forma normalizada sem pontuação nas bordas, para comparar com a tabela."""
    return normalizar_texto(texto).strip(_PONTUACAO_BORDA)


@runtime_checkable
class PastDoneClaimer(Protocol):
    """Fluxo que reconhece "paguei a luz" olhando as pendentes da pessoa."""

    async def claims_past(self, text: str, user_id: UsuarioId) -> bool: ...


@dataclass(frozen=True, slots=True)
class EtapaComando:
    """Só vale a mensagem inteira: palavra da tabela ou comando (guilda, ligar, "fiz N")."""

    nome: ClassVar[str] = "comando"

    registro: RegistroFluxos
    config: ConfiguracaoPort | None = None

    def _liberado(self, chave: str, contexto: Contexto) -> bool:
        """Desligada ou antes do cadastro, a mensagem segue o caminho normal."""
        if self.config is None or self.config.get(chave) != "true":
            return False
        return contexto.usuario.status not in ("novo", "em_cadastro")

    def _is_link_command(self, texto: str) -> bool:
        """Com a chave ligada, vale também antes do cadastro."""
        if self.config is None or self.config.get("ligar_whatsapp_ativo") != "true":
            return False
        return parse_link_command(texto) is not None

    def _is_goal_command(self, entrada: MensagemRecebida, contexto: Contexto) -> bool:
        """``META 5`` e ``SEM META``: só digitados, com a meta diária ligada."""
        if entrada.encaminhada or not self._liberado("meta_diaria_ativa", contexto):
            return False
        return parse_goal_command(entrada.texto) is not None

    def _is_summary_command(self, entrada: MensagemRecebida, contexto: Contexto) -> bool:
        """``RESUMO 20:00``: só digitado, com o fechamento e o jogo único ligados."""
        if entrada.encaminhada or contexto.usuario.status in ("novo", "em_cadastro"):
            return False
        if self.config is None or not summary_active(self.config):
            return False
        return parse_summary_command(entrada.texto) is not None

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida):
            return None
        nome = self.registro.comandos.get(normalizar_comando(entrada.texto))
        registered = contexto.usuario.status not in ("novo", "em_cadastro")
        if nome in _AFTER_SIGNUP and not registered:
            return None
        # "Terminei a 2", "já fiz o pão": só de quem escreveu, nunca de texto encaminhado.
        done = None if entrada.encaminhada or not registered else parse_done(entrada.texto)
        if done is not None and (nome is None or nome == _CONCLUIR):
            if estado is not None and estado.fluxo == _CONCLUIR and not done.bare:
                return None  # a escolha é da lista mostrada: o próprio fluxo responde
            nome = self.registro.comandos.get("fiz")
        # Com uma lista a confirmar, "tira o pão" e "não era isso" falam dela, não do já salvo.
        pending_list = estado is not None and estado.fluxo == "captura" and "n" in estado.dados
        # "Mostra a lista", "apaga tudo": só de quem escreveu e já se cadastrou. Antes do
        # remover, para "apaga tudo" não virar o nome de uma tarefa.
        if nome is None and registered and not entrada.encaminhada:
            query = parse_query(entrada.texto)
            reply = None if query is None else _QUERY_REPLIES.get(query)
            if reply is None:
                nome = query
            elif not pending_list:
                return Decisao(etapa="comando", acoes=[EnviarTexto(ChaveTexto(reply))])
        own_request = registered and not entrada.encaminhada and not pending_list
        remover = self.registro.obter(_REMOVE)
        if nome is None and own_request and remover is not None:
            numbered = bool(parse_remove_numbers(entrada.texto))
            if (
                numbered
                and estado is not None
                and estado.fluxo in _NUMBERED_LISTS
                and "n" in estado.dados
            ):  # "remove a 2" fala da lista na tela
                shown = replace(estado, fluxo=_REMOVE, passo="tarefa")
                return await _tratar(remover, entrada, shown, contexto, "comando", _REMOVE)
            if numbered or parse_remove(entrada.texto):
                nome = _REMOVE
        if nome is None and own_request:
            done_flow = self.registro.obter(_CONCLUIR)
            if isinstance(done_flow, PastDoneClaimer) and await done_flow.claims_past(
                entrada.texto, contexto.usuario.id
            ):
                nome = _CONCLUIR
        if nome is None and is_send_for_me(entrada.texto):
            nome = _CUTUCADA
        if nome is None and parse_guild_command(entrada.texto) is not None:
            nome = _GUILDA
        if nome is None and self._is_link_command(entrada.texto):
            nome = LINK_FLOW
        if nome is None and self._is_goal_command(entrada, contexto):
            nome = "meta"
        if nome is None and self._is_summary_command(entrada, contexto):
            nome = "resumo_horario"
        if nome is None:
            return None
        chave = _CHAVE_DO_COMANDO.get(nome)
        if chave is not None and not self._liberado(chave, contexto):
            return None
        if nome == _VOLTAR and contexto.usuario.status in ("novo", "em_cadastro"):
            # Sem cadastro não há o que retomar: VOLTAR (re)começa o cadastro.
            cadastro = self.config.get("fluxo_cadastro") if self.config is not None else None
            nome = cadastro or "onboarding"
        fluxo = self.registro.obter(nome)
        if fluxo is None:
            return Decisao(etapa="comando", acoes=[EnviarTexto(ChaveTexto("geral.em_breve"))])
        return await _iniciar(fluxo, entrada, contexto, "comando", nome)
