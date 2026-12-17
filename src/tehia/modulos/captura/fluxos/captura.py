from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from typing import ClassVar, Final, Protocol
from zoneinfo import ZoneInfo

from tehia.modulos.captura.dominio.schema_extracao import Peso, TarefaExtraida
from tehia.modulos.captura.tarefa.dominio.tarefa import NovaTarefa, Origem
from tehia.modulos.captura.tarefa.providers.repositorio import RepositorioTarefas
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    ChaveTexto,
    EnviarTexto,
    LimparEstado,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import DadosEstado, EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Err, Ok, Resultado


class ExtratorTarefas(Protocol):
    """Porta de extração (satisfeita por ``ExtrairTarefas``)."""

    async def executar(
        self, usuario_id: UsuarioId, texto: str, agora: datetime | None = None
    ) -> Resultado[list[TarefaExtraida], Erro]: ...


_CONFIRMAR = ChaveTexto("captura.confirmar")
_CONFIRMAR_ENCAMINHADA = ChaveTexto("captura.encaminhada.confirmar")
_OPCAO_SALVAR = ChaveTexto("captura.opcao_salvar")
_OPCAO_MUDAR = ChaveTexto("captura.opcao_mudar")
_OPCAO_DESCARTAR = ChaveTexto("captura.opcao_descartar")
_NAO_ENTENDI = ChaveTexto("captura.nao_entendi")
_PEDIR_TEXTO = ChaveTexto("captura.pedir_texto")
_SALVO = ChaveTexto("captura.salvo")
_DESCARTADO = ChaveTexto("captura.descartado")
_EXPIRADA = ChaveTexto("captura.expirada")

_VALIDADE: Final = timedelta(hours=12)
_PESOS: Final[Mapping[int, Peso]] = {1: 1, 3: 3, 5: 5}


class FluxoCaptura(FluxoPorPassos):
    """Texto livre (ou áudio já transcrito) vira tarefas, com confirmação.

    O texto original nunca é guardado: o estado leva só as descrições
    extraídas (até 120 caracteres cada), o peso e o momento.
    """

    nome: ClassVar[str] = "captura"
    passos: ClassVar[Mapping[str, str]] = {
        "confirmacao": "_passo_confirmacao",
        "aguardando_texto": "_passo_aguardando_texto",
    }

    def __init__(self, extrator: ExtratorTarefas, tarefas: RepositorioTarefas) -> None:
        self._extrator = extrator
        self._tarefas = tarefas

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, MensagemRecebida):
            return Ok([EnviarTexto(_PEDIR_TEXTO), self.salvar("aguardando_texto", {})])
        return Ok(await self._extrair(entrada, contexto))

    async def _extrair(self, entrada: MensagemRecebida, contexto: Contexto) -> list[Acao]:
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
        if isinstance(resultado, Err) or not resultado.valor:
            return [EnviarTexto(_NAO_ENTENDI), LimparEstado()]
        return self._confirmar(resultado.valor, origem, contexto)

    def _confirmar(
        self, tarefas: Sequence[TarefaExtraida], origem: Origem, contexto: Contexto
    ) -> list[Acao]:
        expira_em = contexto.agora + _VALIDADE
        resumo = _resumo(tarefas, contexto.usuario.fuso)
        # Encaminhada sempre confirma, mesmo com uma só tarefa (como as demais).
        chave = _CONFIRMAR_ENCAMINHADA if origem is Origem.ENCAMINHADA else _CONFIRMAR
        pergunta = self.perguntar(
            chave,
            (_OPCAO_SALVAR, _OPCAO_MUDAR, _OPCAO_DESCARTAR),
            contexto,
            _VALIDADE,
        )
        com_resumo = replace(pergunta, variaveis={"resumo": resumo})
        return [com_resumo, self.salvar("confirmacao", _empacotar(tarefas, origem, expira_em))]

    async def _passo_aguardando_texto(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if not isinstance(entrada, MensagemRecebida):
            return Ok([EnviarTexto(_PEDIR_TEXTO), self.salvar("aguardando_texto", {})])
        return Ok(await self._extrair(entrada, contexto))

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
        if escolha == "1":
            return Ok(await self._salvar_tarefas(tarefas, origem, contexto))
        if escolha == "2":
            return Ok([EnviarTexto(_PEDIR_TEXTO), self.salvar("aguardando_texto", {})])
        if escolha == "3":
            return Ok([EnviarTexto(_DESCARTADO), LimparEstado()])
        return Ok(self._confirmar(tarefas, origem, contexto))

    async def _salvar_tarefas(
        self, tarefas: Sequence[TarefaExtraida], origem: Origem, contexto: Contexto
    ) -> list[Acao]:
        novas = [NovaTarefa(t.descricao, origem, t.peso, t.quando) for t in tarefas]
        criadas = await self._tarefas.criar(contexto.usuario.id, novas, contexto.agora)
        acoes: list[Acao] = [
            Agendar(
                chave=f"lembrete.{tarefa.id}.1",
                quando=tarefa.quando,
                fluxo="lembrete",
                tipo="lembrete.toque",
                dados={
                    "tarefa_id": str(tarefa.id),
                    "toque": 1,
                    "devido_em": tarefa.quando.isoformat(),
                },
            )
            for tarefa in criadas
            if tarefa.quando is not None
        ]
        return [*acoes, EnviarTexto(_SALVO), LimparEstado()]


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


def _resumo(tarefas: Sequence[TarefaExtraida], fuso: str) -> str:
    zona = ZoneInfo(fuso)
    linhas: list[str] = []
    for indice, tarefa in enumerate(tarefas, start=1):
        if tarefa.quando is None:
            linhas.append(f"{indice}. {tarefa.descricao}")
        else:
            data = tarefa.quando.astimezone(zona).strftime("%d/%m às %H:%M")
            linhas.append(f"{indice}. {tarefa.descricao} ({data})")
    return "\n".join(linhas)


def _empacotar(
    tarefas: Sequence[TarefaExtraida], origem: Origem, expira_em: datetime
) -> DadosEstado:
    dados: dict[str, str | int | bool | None] = {
        "origem": origem.value,
        "expira_em": expira_em.isoformat(),
        "n": len(tarefas),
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
        if candidato in {"1", "2", "3"}:
            return candidato
    return None
