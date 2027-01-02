import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import ClassVar, Final, Protocol
from zoneinfo import ZoneInfo

import structlog

from tehia.modulos.captura.dominio.schema_extracao import (
    MAXIMO_DESCRICAO,
    Peso,
    TarefaExtraida,
)
from tehia.modulos.captura.tarefa.dominio.criacao import clean_text, free_slots
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.shared.conversa.acoes import (
    Acao,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
    SalvarEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import AWAITS_CONFIRMATION, DadosEstado, EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.conversa.reminders import schedule_reminder
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.task_actions import TaskActionsPort
from tehia.shared.resultado import Err, Ok, Resultado


class ExtratorTarefas(Protocol):
    """Porta de extração (satisfeita por ``ExtrairTarefas``).

    Com ``pendentes``, o retorno é a lista completa revisada; vazia significa
    que não há nada a aplicar.
    """

    async def executar(
        self,
        usuario_id: UsuarioId,
        texto: str,
        agora: datetime | None = None,
        pendentes: Sequence[TarefaExtraida] = (),
    ) -> Resultado[list[TarefaExtraida], Erro]: ...


_CONFIRMAR = ChaveTexto("captura.confirmar")
_NOTED = ChaveTexto("captura.anotado")
_ALREADY_SAVED = ChaveTexto("captura.ja_salvo")
_CONFIRMAR_ENCAMINHADA = ChaveTexto("captura.encaminhada.confirmar")
_OPCAO_SALVAR = ChaveTexto("captura.opcao_salvar")
_OPCAO_MUDAR = ChaveTexto("captura.opcao_mudar")
_OPCAO_MUDAR_PESO = ChaveTexto("captura.opcao_mudar_peso")
_OPCAO_DESCARTAR = ChaveTexto("captura.opcao_descartar")
_NAO_ENTENDI = ChaveTexto("captura.nao_entendi")
_PEDIR_TEXTO = ChaveTexto("captura.pedir_texto")
_SEM_TAREFA = ChaveTexto("captura.sem_tarefa")
_NOT_FOUND = ChaveTexto("captura.nao_achei")
_DEFAULT_HELP = ChaveTexto("comandos.ajuda.lista")
# Marca no estado ``aguardando_texto``: a mensagem anterior não tinha tarefa.
_MISSED: Final = "sem"
_IA_FORA = ChaveTexto("captura.ia_fora")
_LIMITE = ChaveTexto("captura.limite")
# Erro da extração -> o que dizer. Fora daqui é "não entendi".
_ERRO_DA_IA: Final[Mapping[str, ChaveTexto]] = {
    "captura.limite_diario": _LIMITE,
    "captura.ia_indisponivel": _IA_FORA,
    "captura.ia_falhou": _IA_FORA,
}
_O_QUE_MUDAR = ChaveTexto("captura.o_que_mudar")
_NAO_AJUSTEI = ChaveTexto("captura.nao_ajustei")
_SALVO = ChaveTexto("captura.salvo")
_LIST_FULL = ChaveTexto("captura.lista_cheia")
_PARTLY_FULL = ChaveTexto("captura.lista_cheia_parte")
_DESCARTADO = ChaveTexto("captura.descartado")
_EXPIRADA = ChaveTexto("captura.expirada")
_PEDIR_TAREFA_PESO = ChaveTexto("captura.peso.pergunta_tarefa")
_PEDIR_NOVO_PESO = ChaveTexto("captura.peso.pergunta_novo_peso")
_OPCAO_PESO_LEVE = ChaveTexto("captura.peso.opcao_leve")
_OPCAO_PESO_MEDIA = ChaveTexto("captura.peso.opcao_media")
_OPCAO_PESO_CRITICA = ChaveTexto("captura.peso.opcao_critica")
_PESO_CONFIRMADO = ChaveTexto("captura.peso.confirmado")

_OPCOES_PESO: Final[tuple[ChaveTexto, ...]] = (
    _OPCAO_PESO_LEVE,
    _OPCAO_PESO_MEDIA,
    _OPCAO_PESO_CRITICA,
)


_log = structlog.get_logger()
_VALIDADE: Final = timedelta(hours=12)
_PESOS: Final[Mapping[int, Peso]] = {1: 1, 3: 3, 5: 5}
# Respostas inválidas seguidas num passo de escolha; ao passar do limite, vira nova captura.
_INVALIDAS: Final = "inv"
_MAX_INVALIDAS: Final = 1
_MIN_PALAVRAS_NOVA_CAPTURA: Final = 3
# Frases curtas que valem como "1 - Salvar" (só na confirmação; comparação exata).
_FRASES_SALVAR: Final = frozenset(
    {
        "sim",
        "s",
        "ok",
        "salvar",
        "salva",
        "pode salvar",
        "sim pode salvar",
        "pode salvar sim",
        "isso",
        "isso mesmo",
    }
)


# "e leite", "mais café": acréscimo que dispensa a IA.
_APPEND: Final = re.compile(r"(?:e tamb[eé]m|tamb[eé]m|e|mais)\s+(.+)", re.IGNORECASE)
_MAX_APPEND_WORDS: Final = 4
_MAX_TASKS: Final = 10
# Com uma destas, é ajuste de horário ou pedido sobre a lista, não um item novo.
_APPEND_BLOCKERS: Final = frozenset(
    "hoje amanha agora depois tarde cedo noite manha semana mes dia as ate antes "
    "segunda terca quarta quinta sexta sabado domingo muda troca tira apaga remove "
    "nao mudar salvar salva outros outras resto tarefas itens lista comandos".split()
)


def _appended(entrada: MensagemRecebida) -> str | None:
    """O item de uma mensagem curta do tipo "e leite"; senão ``None``."""
    if entrada.encaminhada:
        return None
    texto = entrada.texto.strip()
    # Pergunta ("e os outros?") não é item: nunca vira tarefa.
    if texto.endswith("?"):
        return None
    found = _APPEND.fullmatch(texto.rstrip(".!"))
    if found is None:
        return None
    item = found.group(1).strip()
    words = _normalizar_frase(item).split()
    if not words or len(words) > _MAX_APPEND_WORDS or len(item) > MAXIMO_DESCRICAO:
        return None
    if any(w in _APPEND_BLOCKERS or any(c.isdigit() for c in w) for w in words):
        return None
    return item


def _invalidas(dados: DadosEstado) -> int:
    valor = dados.get(_INVALIDAS)
    return valor if isinstance(valor, int) and not isinstance(valor, bool) else 0


def _normalizar_frase(texto: str) -> str:
    """Minúsculas, sem acento nem pontuação, com espaços simples."""
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    letras = "".join(c if c.isalnum() else " " for c in sem_acento if not unicodedata.combining(c))
    return " ".join(letras.split())


def _quer_salvar(entrada: Entrada) -> bool:
    """ "Sim"/"pode salvar" sozinhos (texto ou áudio) confirmam, como a opção 1."""
    return isinstance(entrada, MensagemRecebida) and (
        _normalizar_frase(entrada.texto) in _FRASES_SALVAR
    )


def _resposta_curta(entrada: MensagemRecebida) -> bool:
    """Confirmação ou número solto: tratado só por código."""
    return _quer_salvar(entrada) or _normalizar_frase(entrada.texto).isdigit()


def _mudou_de_assunto(entrada: Entrada, estado: EstadoConversa) -> bool:
    """Texto que claramente não é a escolha esperada: áudio, encaminhada, frase
    de 3 palavras ou mais, ou a segunda resposta inválida seguida. Confirmação
    ("sim") e número solto nunca contam: não vão à IA."""
    if not isinstance(entrada, MensagemRecebida) or not entrada.texto.strip():
        return False
    if _resposta_curta(entrada):
        return False
    if entrada.tipo == "audio" or entrada.encaminhada:
        return True
    palavras = len(entrada.texto.split())
    return palavras >= _MIN_PALAVRAS_NOVA_CAPTURA or _invalidas(estado.dados) >= _MAX_INVALIDAS


def _contar_invalida(acoes: list[Acao], estado: EstadoConversa) -> list[Acao]:
    """Anota mais uma resposta inválida no estado salvo pela repetição da pergunta."""
    marcado = _invalidas(estado.dados) + 1
    return [
        replace(a, dados={**a.dados, _INVALIDAS: marcado}) if isinstance(a, SalvarEstado) else a
        for a in acoes
    ]


def _rotulo_peso(peso: int) -> str:
    """Retorna o rótulo em pt-BR para o peso da tarefa."""
    if peso == PesoTarefa.LEVE:
        return "leve"
    if peso == PesoTarefa.MEDIA:
        return "média"
    if peso == PesoTarefa.CRITICA:
        return "crítica"
    return str(peso)


class FluxoCaptura(FluxoPorPassos):
    """Texto livre (ou áudio já transcrito) vira tarefas, com confirmação.

    Com uma lista aguardando confirmação, a correção é aplicada sobre ela e
    só é salva depois de nova confirmação.

    O texto original nunca é guardado: o estado leva só as descrições
    extraídas (até 120 caracteres cada), o peso e o momento.
    """

    nome: ClassVar[str] = "captura"
    passos: ClassVar[Mapping[str, str]] = {
        "confirmacao": "_passo_confirmacao",
        "aguardando_texto": "_passo_aguardando_texto",
        "mudar_peso_tarefa": "_passo_mudar_peso_tarefa",
        "mudar_peso_valor": "_passo_mudar_peso_valor",
    }

    def __init__(
        self,
        extrator: ExtratorTarefas,
        tarefas: RepositorioTarefas,
        *,
        show_weight: bool = True,
        actions: TaskActionsPort | None = None,
        help_actions: Callable[[], list[Acao]] | None = None,
    ) -> None:
        """Sem ``show_weight`` (jogo único), o peso é gravado mas nunca mostrado.

        Com ``actions``, a tarefa da própria pessoa é salva direto, com "desfaz";
        a encaminhada continua pedindo confirmação. Sem ele, tudo confirma.
        ``help_actions`` monta o texto de ajuda da segunda mensagem sem tarefa.
        """
        self._help_actions = help_actions
        self._actions = actions
        self._extrator = extrator
        self._tarefas = tarefas
        self._show_weight = show_weight

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, MensagemRecebida):
            return Ok([EnviarTexto(_PEDIR_TEXTO), self.salvar("aguardando_texto", {})])
        return Ok(await self._extrair(entrada, contexto))

    async def _follow_up(self, entrada: MensagemRecebida, contexto: Contexto) -> list[Acao] | None:
        """ "sim" e "e leite" logo depois de anotar, sem IA."""
        if self._actions is None or entrada.encaminhada:
            return None
        item = _appended(entrada)
        confirms = _quer_salvar(entrada) or _normalizar_frase(entrada.texto) == "1"
        if not (confirms or item) or not await self._actions.recent_creation(
            contexto.usuario.id, contexto.agora
        ):
            return None
        if item is None:
            return [EnviarTexto(_ALREADY_SAVED), LimparEstado()]
        origin = Origem.AUDIO if entrada.tipo == "audio" else Origem.TEXTO
        return await self._salvar_tarefas([TarefaExtraida(item)], origin, contexto, direct=True)

    async def _extrair(
        self, entrada: MensagemRecebida, contexto: Contexto, *, missed: bool = False
    ) -> list[Acao]:
        """Com ``missed``, a mensagem anterior também não tinha tarefa."""
        followed = await self._follow_up(entrada, contexto)
        if followed is not None:
            return followed
        if entrada.encaminhada:
            # Encaminhada: "agora" do prompt é quando foi recebida, não o
            # processamento. Texto e áudio seguem com a referência padrão.
            referencia = _instante_recebimento(entrada.recebida_em, contexto.agora)
            resultado = await self._extrator.executar(
                contexto.usuario.id, entrada.texto, referencia
            )
            origem = Origem.ENCAMINHADA
        else:
            resultado = await self._extrator.executar(contexto.usuario.id, entrada.texto)
            origem = Origem.AUDIO if entrada.tipo == "audio" else Origem.TEXTO
        if isinstance(resultado, Err):
            _log.warning(
                "captura.extracao_falhou",
                codigo=resultado.erro.codigo,
                tipo="audio" if entrada.tipo == "audio" else "texto",
            )
            chave = _ERRO_DA_IA.get(resultado.erro.codigo, _NAO_ENTENDI)
            return [EnviarTexto(chave), LimparEstado()]
        if not resultado.valor:
            _log.info("captura.sem_tarefas")
            return self._nothing_found(entrada, missed)
        if self._actions is not None and origem is not Origem.ENCAMINHADA:
            return await self._salvar_tarefas(resultado.valor, origem, contexto, direct=True)
        return self._confirmar(resultado.valor, origem, contexto)

    async def without_task(
        self, entrada: MensagemRecebida, estado: EstadoConversa | None, contexto: Contexto
    ) -> list[Acao]:
        """Para quem já sabe que não há tarefa nova: responde sem chamar a IA.

        "sim" e "e leite" logo depois de anotar continuam valendo.
        """
        followed = await self._follow_up(entrada, contexto)
        if followed is not None:
            return followed
        missed = estado is not None and estado.dados.get(_MISSED) == 1
        return self._nothing_found(entrada, missed)

    def _nothing_found(self, entrada: MensagemRecebida, missed: bool) -> list[Acao]:
        """Orienta quem pediu algo; na segunda vez seguida, manda a ajuda.

        A encaminhada não é pedido à Tehia: recebe o convite de sempre.
        """
        if entrada.encaminhada:
            return [EnviarTexto(_SEM_TAREFA), self.salvar("aguardando_texto", {})]
        if not missed:
            return [EnviarTexto(_NOT_FOUND), self.salvar("aguardando_texto", {_MISSED: 1})]
        if self._help_actions is None:
            return [EnviarTexto(_DEFAULT_HELP), LimparEstado()]
        return [*self._help_actions(), LimparEstado()]

    async def _revisar(
        self,
        entrada: MensagemRecebida,
        tarefas: Sequence[TarefaExtraida],
        origem: Origem,
        expira_em: datetime,
        contexto: Contexto,
    ) -> list[Acao]:
        """Aplica a mensagem sobre a lista pendente, que nunca é apagada aqui."""
        referencia: datetime | None = None
        if entrada.encaminhada:
            referencia = _instante_recebimento(entrada.recebida_em, contexto.agora)
        resultado = await self._extrator.executar(
            contexto.usuario.id, entrada.texto, referencia, pendentes=tarefas
        )
        if isinstance(resultado, Err) or not resultado.valor:
            codigo = resultado.erro.codigo if isinstance(resultado, Err) else "vazia"
            _log.warning("captura.revisao_nao_aplicada", codigo=codigo)
            # Mesma lista e mesmo prazo: falha não renova a confirmação.
            repetida = self._confirmar(tarefas, origem, contexto, expira_em)
            return [EnviarTexto(_NAO_AJUSTEI), *repetida]
        if entrada.encaminhada:
            origem = Origem.ENCAMINHADA
        return self._confirmar(resultado.valor, origem, contexto)

    def _confirmar(
        self,
        tarefas: Sequence[TarefaExtraida],
        origem: Origem,
        contexto: Contexto,
        expira_em: datetime | None = None,
    ) -> list[Acao]:
        if expira_em is None:
            expira_em = contexto.agora + _VALIDADE
        resumo = _resumo(tarefas, contexto.usuario.fuso, self._show_weight)
        # Encaminhada sempre confirma, mesmo com uma só tarefa (como as demais).
        chave = _CONFIRMAR_ENCAMINHADA if origem is Origem.ENCAMINHADA else _CONFIRMAR
        opcoes = (
            (_OPCAO_SALVAR, _OPCAO_MUDAR, _OPCAO_MUDAR_PESO, _OPCAO_DESCARTAR)
            if self._show_weight
            else (_OPCAO_SALVAR, _OPCAO_MUDAR, _OPCAO_DESCARTAR)
        )
        pergunta = self.perguntar(chave, opcoes, contexto, expira_em - contexto.agora)
        com_resumo = replace(pergunta, variaveis={"resumo": resumo})
        return [com_resumo, self.salvar("confirmacao", _empacotar(tarefas, origem, expira_em))]

    async def _passo_aguardando_texto(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        pacote = _desempacotar(estado.dados)
        if pacote is None:
            # Sem lista pendente: o texto é uma captura nova.
            if not isinstance(entrada, MensagemRecebida):
                return Ok([EnviarTexto(_PEDIR_TEXTO), self.salvar("aguardando_texto", {})])
            missed = estado.dados.get(_MISSED) == 1
            return Ok(await self._extrair(entrada, contexto, missed=missed))
        # Opção, número ou "sim": responde como na confirmação, sem IA.
        if isinstance(entrada, RespostaOpcao) or (
            isinstance(entrada, MensagemRecebida) and _resposta_curta(entrada)
        ):
            return await self._passo_confirmacao(entrada, estado, contexto)
        tarefas, origem, expira_em = pacote
        if contexto.agora >= expira_em:
            return Ok([EnviarTexto(_EXPIRADA), LimparEstado()])
        added = self._append(entrada, tarefas, origem, expira_em, contexto)
        if added is not None:
            return Ok(added)
        if not isinstance(entrada, MensagemRecebida) or not entrada.texto.strip():
            return Ok(self._pedir_ajuste(tarefas, origem, expira_em))
        return Ok(await self._revisar(entrada, tarefas, origem, expira_em, contexto))

    def _append(
        self,
        entrada: Entrada,
        tarefas: Sequence[TarefaExtraida],
        origem: Origem,
        expira_em: datetime,
        contexto: Contexto,
    ) -> list[Acao] | None:
        if not isinstance(entrada, MensagemRecebida) or len(tarefas) >= _MAX_TASKS:
            return None
        item = _appended(entrada)
        if item is None:
            return None
        return self._confirmar([*tarefas, TarefaExtraida(item)], origem, contexto, expira_em)

    def _pedir_ajuste(
        self, tarefas: Sequence[TarefaExtraida], origem: Origem, expira_em: datetime
    ) -> list[Acao]:
        dados = _empacotar(tarefas, origem, expira_em)
        return [EnviarTexto(_O_QUE_MUDAR), self.salvar("aguardando_texto", dados)]

    async def _passo_confirmacao(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        pacote = _desempacotar(estado.dados)
        if pacote is None:
            return Ok([EnviarTexto(_NAO_ENTENDI), LimparEstado()])
        tarefas, origem, expira_em = pacote
        if contexto.agora >= expira_em:
            return Ok([EnviarTexto(_EXPIRADA), LimparEstado()])
        escolha = _escolha(entrada)
        if escolha == "1" or (escolha is None and _quer_salvar(entrada)):
            return Ok(await self._salvar_tarefas(tarefas, origem, contexto))
        if escolha == "2":
            return Ok(self._pedir_ajuste(tarefas, origem, expira_em))
        if escolha == "3":
            return Ok([EnviarTexto(_DESCARTADO), LimparEstado()])
        if escolha == "4" and self._show_weight:
            return Ok(self._iniciar_mudar_peso(tarefas, origem, expira_em, contexto))
        added = self._append(entrada, tarefas, origem, expira_em, contexto)
        if added is not None:
            return Ok(added)
        if _mudou_de_assunto(entrada, estado) and isinstance(entrada, MensagemRecebida):
            return Ok(await self._revisar(entrada, tarefas, origem, expira_em, contexto))
        return Ok(_contar_invalida(self._confirmar(tarefas, origem, contexto), estado))

    def _iniciar_mudar_peso(
        self,
        tarefas: Sequence[TarefaExtraida],
        origem: Origem,
        expira_em: datetime,
        contexto: Contexto,
    ) -> list[Acao]:
        """Inicia o fluxo de mudança de peso."""
        if len(tarefas) == 1:
            # Se só tem uma tarefa, pula direto para escolher o novo peso
            tarefa = tarefas[0]
            pergunta = self.perguntar(
                _PEDIR_NOVO_PESO,
                _OPCOES_PESO,
                contexto,
                _VALIDADE,
            )
            com_tarefa = replace(pergunta, variaveis={"tarefa": tarefa.descricao})
            return [
                com_tarefa,
                self.salvar(
                    "mudar_peso_valor",
                    _empacotar_mudar_peso(tarefas, origem, expira_em, 0),
                ),
            ]
        # Múltiplas tarefas: envia texto com lista numerada das tarefas
        resumo = _resumo(tarefas, contexto.usuario.fuso)
        texto = EnviarTexto(_PEDIR_TAREFA_PESO, variaveis={"resumo": resumo})
        return [
            texto,
            self.salvar(
                "mudar_peso_tarefa",
                _empacotar_mudar_peso(tarefas, origem, expira_em, None),
            ),
        ]

    def _voltar_sem_peso(
        self, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        """Pergunta de peso que ficou aberta quando o jogo único foi ligado."""
        pacote = _desempacotar(estado.dados)
        if pacote is None:
            return Ok([EnviarTexto(_NAO_ENTENDI), LimparEstado()])
        tarefas, origem, expira_em = pacote
        if contexto.agora >= expira_em:
            return Ok([EnviarTexto(_EXPIRADA), LimparEstado()])
        return Ok(self._confirmar(tarefas, origem, contexto, expira_em))

    async def _passo_mudar_peso_tarefa(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not self._show_weight:
            return self._voltar_sem_peso(estado, contexto)
        pacote = _desempacotar_mudar_peso_tarefa(estado.dados)
        if pacote is None:
            return Ok([EnviarTexto(_NAO_ENTENDI), LimparEstado()])
        tarefas, origem, expira_em = pacote
        if contexto.agora >= expira_em:
            return Ok([EnviarTexto(_EXPIRADA), LimparEstado()])
        escolha = _escolha(entrada)
        indice = int(escolha) - 1 if escolha is not None else -1
        if not (0 <= indice < len(tarefas)):
            if _mudou_de_assunto(entrada, estado) and isinstance(entrada, MensagemRecebida):
                return Ok(await self._revisar(entrada, tarefas, origem, expira_em, contexto))
            repetida = self._iniciar_mudar_peso(tarefas, origem, expira_em, contexto)
            return Ok(_contar_invalida(repetida, estado))
        # Pergunta o novo peso para a tarefa selecionada
        tarefa = tarefas[indice]
        pergunta = self.perguntar(
            _PEDIR_NOVO_PESO,
            _OPCOES_PESO,
            contexto,
            _VALIDADE,
        )
        com_tarefa = replace(pergunta, variaveis={"tarefa": tarefa.descricao})
        return Ok(
            [
                com_tarefa,
                self.salvar(
                    "mudar_peso_valor",
                    _empacotar_mudar_peso(tarefas, origem, expira_em, indice),
                ),
            ]
        )

    async def _passo_mudar_peso_valor(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not self._show_weight:
            return self._voltar_sem_peso(estado, contexto)
        pacote = _desempacotar_mudar_peso_valor(estado.dados)
        if pacote is None:
            return Ok([EnviarTexto(_NAO_ENTENDI), LimparEstado()])
        tarefas, origem, expira_em, indice_tarefa = pacote
        if contexto.agora >= expira_em:
            return Ok([EnviarTexto(_EXPIRADA), LimparEstado()])
        escolha = _escolha(entrada)
        if escolha not in ("1", "2", "3"):
            if _mudou_de_assunto(entrada, estado) and isinstance(entrada, MensagemRecebida):
                return Ok(await self._revisar(entrada, tarefas, origem, expira_em, contexto))
            # Repete a pergunta do novo peso
            tarefa = tarefas[indice_tarefa]
            pergunta = self.perguntar(
                _PEDIR_NOVO_PESO,
                _OPCOES_PESO,
                contexto,
                _VALIDADE,
            )
            com_tarefa = replace(pergunta, variaveis={"tarefa": tarefa.descricao})
            repetida: list[Acao] = [com_tarefa, self.salvar("mudar_peso_valor", estado.dados)]
            return Ok(_contar_invalida(repetida, estado))
        # Mapeia a escolha para o peso
        peso_map: dict[str, Peso] = {"1": 1, "2": 3, "3": 5}
        novo_peso = peso_map[escolha]
        # Atualiza o peso da tarefa
        tarefas_atualizadas = list(tarefas)
        tarefas_atualizadas[indice_tarefa] = replace(
            tarefas_atualizadas[indice_tarefa], peso=novo_peso
        )
        tarefa_atualizada = tarefas_atualizadas[indice_tarefa]
        peso_label = _rotulo_peso(novo_peso)
        # Volta para a confirmação com as tarefas atualizadas
        acoes_confirmacao = self._confirmar(tarefas_atualizadas, origem, contexto)
        # Envia mensagem de confirmação do peso alterado antes de mostrar a confirmação
        confirmacao_peso = EnviarTexto(
            _PESO_CONFIRMADO,
            variaveis={"tarefa": tarefa_atualizada.descricao, "peso_label": peso_label},
        )
        return Ok([confirmacao_peso, *acoes_confirmacao])

    async def _salvar_tarefas(
        self,
        tarefas: Sequence[TarefaExtraida],
        origem: Origem,
        contexto: Contexto,
        *,
        direct: bool = False,
    ) -> list[Acao]:
        # Mesmas regras de texto e de teto da web e do Muse.
        valid = [
            replace(t, descricao=text)
            for t in tarefas
            if (text := clean_text(t.descricao)) is not None
        ]
        if not valid:
            return [EnviarTexto(_NAO_ENTENDI), LimparEstado()]
        room = free_slots(await self._tarefas.pending_count(contexto.usuario.id))
        if not room:
            return [EnviarTexto(_LIST_FULL), LimparEstado()]
        kept = valid[:room]
        overflow: list[Acao] = [EnviarTexto(_PARTLY_FULL)] if len(kept) < len(valid) else []
        novas = [NovaTarefa(t.descricao, origem, t.peso, t.quando) for t in kept]
        criadas = await self._tarefas.criar(contexto.usuario.id, novas, contexto.agora)
        if self._actions is not None:
            await self._actions.record_created(
                contexto.usuario.id, [t.id for t in criadas], contexto.agora
            )
        acoes: list[Acao] = [
            schedule_reminder(tarefa.id, tarefa.quando, contexto.agora)
            for tarefa in criadas
            if tarefa.quando is not None
        ]
        if direct:
            resumo = _resumo(kept, contexto.usuario.fuso, self._show_weight)
            return [*acoes, EnviarTexto(_NOTED, {"resumo": resumo}), *overflow, LimparEstado()]
        return [*acoes, EnviarTexto(_SALVO), *overflow, LimparEstado()]


def _instante_epoch(texto: str) -> datetime | None:
    """Converte segundos (ou milissegundos) desde a época em instante UTC."""
    try:
        numero = float(texto)
    except ValueError:
        return None
    segundos = numero / 1000 if numero >= 100_000_000_000 else numero
    try:
        return datetime.fromtimestamp(segundos, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None


def _instante_recebimento(valor: str, alternativa: datetime) -> datetime:
    """Lê ``recebida_em`` como instante; sem leitura válida, usa a alternativa.

    Aceita ISO 8601 com fuso (ex.: ``2026-12-12T12:00:00Z``) e o carimbo em
    segundos da Evolution. ISO sem fuso ganha o fuso da alternativa.
    """
    texto = valor.strip()
    if not texto:
        return alternativa
    if texto.lstrip("+-").isdigit():
        convertido_epoch = _instante_epoch(texto)
        return convertido_epoch if convertido_epoch is not None else alternativa
    normalizado = texto[:-1] + "+00:00" if texto.endswith(("Z", "z")) else texto
    try:
        convertido = datetime.fromisoformat(normalizado)
    except ValueError:
        return alternativa
    if convertido.tzinfo is None or convertido.utcoffset() is None:
        return convertido.replace(tzinfo=alternativa.tzinfo or UTC)
    return convertido


def _resumo(tarefas: Sequence[TarefaExtraida], fuso: str, show_weight: bool = True) -> str:
    zona = ZoneInfo(fuso)
    linhas: list[str] = []
    for indice, tarefa in enumerate(tarefas, start=1):
        peso = f" ({_rotulo_peso(tarefa.peso)})" if show_weight else ""
        if tarefa.quando is None:
            linhas.append(f"{indice}. {tarefa.descricao}{peso}")
        else:
            data = tarefa.quando.astimezone(zona).strftime("%d/%m às %H:%M")
            linhas.append(f"{indice}. {tarefa.descricao} ({data}){peso}")
    return "\n".join(linhas)


def _empacotar(
    tarefas: Sequence[TarefaExtraida], origem: Origem, expira_em: datetime
) -> DadosEstado:
    dados: dict[str, str | int | bool | None] = {
        "origem": origem.value,
        "expira_em": expira_em.isoformat(),
        "n": len(tarefas),
        # "Sim" é desta confirmação: a etapa de ack não o engole.
        AWAITS_CONFIRMATION: True,
    }
    for i, tarefa in enumerate(tarefas):
        dados[f"t{i}_d"] = tarefa.descricao
        dados[f"t{i}_q"] = tarefa.quando.isoformat() if tarefa.quando is not None else None
        dados[f"t{i}_p"] = tarefa.peso
    return dados


def _desempacotar(dados: DadosEstado) -> tuple[list[TarefaExtraida], Origem, datetime] | None:
    try:
        n = dados["n"]
        origem = dados["origem"]
        bruto_expira = dados["expira_em"]
        if not (
            isinstance(n, int)
            and isinstance(origem, str)
            and isinstance(bruto_expira, str)
            and not isinstance(n, bool)
        ):
            return None
        tarefas: list[TarefaExtraida] = []
        for i in range(n):
            descricao = dados[f"t{i}_d"]
            quando = dados[f"t{i}_q"]
            peso = dados[f"t{i}_p"]
            if not isinstance(descricao, str) or not isinstance(peso, int):
                return None
            peso_valido = _PESOS.get(peso)
            if peso_valido is None:
                return None
            tarefas.append(
                TarefaExtraida(
                    descricao=descricao,
                    quando=datetime.fromisoformat(quando) if isinstance(quando, str) else None,
                    peso=peso_valido,
                )
            )
        return tarefas, Origem(origem), datetime.fromisoformat(bruto_expira)
    except (KeyError, ValueError):
        return None


def _escolha(entrada: Entrada) -> str | None:
    if isinstance(entrada, RespostaOpcao):
        candidatos: tuple[str, ...] = (entrada.opcao_id.strip(), entrada.texto.strip())
    elif isinstance(entrada, MensagemRecebida):
        candidatos = (entrada.texto.strip(),)
    else:
        return None
    for candidato in candidatos:
        if candidato in {"1", "2", "3", "4"}:
            return candidato
    return None


def _empacotar_mudar_peso(
    tarefas: Sequence[TarefaExtraida],
    origem: Origem,
    expira_em: datetime,
    indice_tarefa: int | None,
) -> DadosEstado:
    """Empacota dados para o fluxo de mudança de peso."""
    dados = dict(_empacotar(tarefas, origem, expira_em))
    if indice_tarefa is not None:
        dados["peso_idx"] = indice_tarefa
    return dados


def _desempacotar_mudar_peso_tarefa(
    dados: DadosEstado,
) -> tuple[list[TarefaExtraida], Origem, datetime] | None:
    """Desempacota dados do fluxo de mudança de peso (passo de escolher tarefa)."""
    base = _desempacotar(dados)
    if base is None:
        return None
    tarefas, origem, expira_em = base
    # Neste passo, peso_idx deve ser None ou ausente
    return tarefas, origem, expira_em


def _desempacotar_mudar_peso_valor(
    dados: DadosEstado,
) -> tuple[list[TarefaExtraida], Origem, datetime, int] | None:
    """Desempacota dados do fluxo de mudança de peso (passo de escolher valor)."""
    base = _desempacotar(dados)
    if base is None:
        return None
    tarefas, origem, expira_em = base
    indice_tarefa = dados.get("peso_idx")
    if not isinstance(indice_tarefa, int) or isinstance(indice_tarefa, bool):
        return None
    return tarefas, origem, expira_em, indice_tarefa
