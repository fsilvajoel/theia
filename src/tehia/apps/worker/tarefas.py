"""Tarefas do worker: a fila entrega a entrada ao motor de conversa (``ProcessarEntrada``)."""

from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID

from procrastinate import App, RetryStrategy

from tehia.modulos.conversa.app.executor import ExecutorEfeitos
from tehia.modulos.conversa.app.processar_entrada import Origem, UnidadeTrabalhoPort
from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.shared.conversa.acoes import Acao, TipoEvento
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import DadosEstado, ValorEstado
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.fila import JSONValue, chave_lock_conversa
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado
from tehia.shared.timings import measure_stage

NOME_TAREFA = "processar_mensagem"
NOME_TAREFA_LIMPEZA = "limpar_estados_expirados"
CRON_LIMPEZA = "0 * * * *"


class ProcessadorEntrada(Protocol):
    """O que a tarefa precisa do motor; ``ProcessarEntrada`` satisfaz esta porta."""

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]: ...


class BaixadorAudio(Protocol):
    """Baixa o áudio de uma mensagem para transcrição; os bytes nunca são guardados."""

    async def baixar(self, mensagem: MensagemRecebida) -> bytes | None: ...


def chave_lock(canal: str, remetente: str) -> str:
    """Lock da fila por remetente (mesma chave do caminho do webhook)."""
    return chave_lock_conversa(canal, remetente)


def serializar_entrada(
    entrada: MensagemRecebida | RespostaOpcao, origem: Origem | None
) -> dict[str, JSONValue]:
    if isinstance(entrada, MensagemRecebida):
        return {
            "tipo": "mensagem",
            "canal": entrada.canal,
            "id_externo": entrada.id_externo,
            "remetente": entrada.remetente,
            "tipo_mensagem": entrada.tipo,
            "texto": entrada.texto,
            "encaminhada": entrada.encaminhada,
            "recebida_em": entrada.recebida_em,
        }
    carga: dict[str, JSONValue] = {
        "tipo": "resposta_opcao",
        "opcao_id": entrada.opcao_id,
        "texto": entrada.texto,
    }
    if origem is not None:
        carga["canal"] = origem.canal
        carga["remetente"] = origem.remetente
    return carga


def _texto(carga: Mapping[str, JSONValue], chave: str) -> str:
    valor = carga.get(chave)
    if not isinstance(valor, str):
        raise ValueError(f"entrada.invalida:{chave}")
    return valor


def desserializar_entrada(
    carga: Mapping[str, JSONValue],
) -> tuple[MensagemRecebida | RespostaOpcao, Origem | None]:
    tipo = _texto(carga, "tipo")
    if tipo == "mensagem":
        encaminhada = carga.get("encaminhada")
        if not isinstance(encaminhada, bool):
            raise ValueError("entrada.invalida:encaminhada")
        mensagem = MensagemRecebida(
            canal=_texto(carga, "canal"),
            id_externo=_texto(carga, "id_externo"),
            remetente=_texto(carga, "remetente"),
            tipo=_texto(carga, "tipo_mensagem"),
            texto=_texto(carga, "texto"),
            encaminhada=encaminhada,
            recebida_em=_texto(carga, "recebida_em"),
        )
        return mensagem, None
    if tipo == "resposta_opcao":
        resposta = RespostaOpcao(opcao_id=_texto(carga, "opcao_id"), texto=_texto(carga, "texto"))
        origem = (
            Origem(canal=_texto(carga, "canal"), remetente=_texto(carga, "remetente"))
            if "canal" in carga
            else None
        )
        return resposta, origem
    raise ValueError("entrada.tipo_desconhecido")


async def diferir_mensagem(
    app: App, entrada: MensagemRecebida | RespostaOpcao, origem: Origem | None = None
) -> int:
    """Enfileira a entrada com o lock do remetente; o app já deve estar aberto."""
    if isinstance(entrada, MensagemRecebida):
        canal, remetente = entrada.canal, entrada.remetente
    elif origem is not None:
        canal, remetente = origem.canal, origem.remetente
    else:
        raise ValueError("entrada.sem_origem")
    tarefa = app.tasks[NOME_TAREFA].configure(lock=chave_lock(canal, remetente))
    return await tarefa.defer_async(entrada=serializar_entrada(entrada, origem))


@dataclass(frozen=True, slots=True)
class EfeitosLembrados(ExecutorEfeitos):
    """Executor de efeitos que lembra a fase 2 ainda não concluída de cada entrada.

    Se a fase 2 falha depois do commit, o retry do job refaz só a fase 2 com as
    mesmas ações. A lista pendente vive na memória do processo; se o worker
    reiniciar, a entrada é descartada em vez de repetir a fase 1.
    """

    pendentes: dict[str, tuple[list[Acao], Contexto]] = field(default_factory=dict)

    async def fase2(self, acoes: Sequence[Acao], contexto: Contexto) -> None:
        self.pendentes[contexto.id_entrada] = (list(acoes), contexto)
        await ExecutorEfeitos.fase2(self, acoes, contexto)
        self.pendentes.pop(contexto.id_entrada, None)


def _id_entrada(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida):
        return entrada.id_externo
    if isinstance(entrada, RespostaOpcao):
        return entrada.opcao_id
    return entrada.id_evento


@dataclass(frozen=True, slots=True)
class ProcessadorIdempotente:
    """Processa cada ``id_entrada`` uma única vez; o retry só conclui a fase 2 pendente."""

    processador: ProcessadorEntrada
    efeitos: EfeitosLembrados
    registro: RegistroExecucao
    relogio: RelogioPort
    unidade_trabalho: UnidadeTrabalhoPort | None = None

    async def executar(
        self,
        entrada: Entrada,
        *,
        audio: bytes | None = None,
        origem: Origem | None = None,
    ) -> Resultado[None, list[Erro]]:
        id_entrada = _id_entrada(entrada)
        chave = f"{id_entrada}:entrada"
        try:
            return await self._processar(entrada, id_entrada, chave, audio, origem)
        finally:
            # As marcas da fase 2 e do eco são gravadas depois do commit da fase 1.
            if self.unidade_trabalho is not None:
                await self.unidade_trabalho.commit()

    async def _processar(
        self,
        entrada: Entrada,
        id_entrada: str,
        chave: str,
        audio: bytes | None,
        origem: Origem | None,
    ) -> Resultado[None, list[Erro]]:
        with measure_stage("preparation"):
            first_time = await self.registro.marcar(chave, self.relogio.agora())
        if not first_time:
            pendente = self.efeitos.pendentes.get(id_entrada)
            if pendente is not None:
                await self.efeitos.fase2(*pendente)
            return Ok(None)
        try:
            resultado = await self.processador.executar(entrada, audio=audio, origem=origem)
        except Exception:
            await self._liberar(id_entrada, chave)
            raise
        if isinstance(resultado, Err):
            await self._liberar(id_entrada, chave)
        return resultado

    async def _liberar(self, id_entrada: str, chave: str) -> None:
        """Sem fase 2 pendente nada foi commitado: o retry pode rodar a fase 1."""
        if id_entrada not in self.efeitos.pendentes:
            await self.registro.desmarcar(chave)


def registrar_tarefas(app: App, processador: ProcessadorEntrada, baixador: BaixadorAudio) -> None:
    @app.task(
        name=NOME_TAREFA,
        queue="default",
        retry=RetryStrategy(max_attempts=3, wait=30),
    )
    async def processar_mensagem(entrada: dict[str, JSONValue]) -> None:
        """Desserializa a entrada, baixa o áudio (se houver) e chama o motor."""
        mensagem, origem = desserializar_entrada(entrada)
        audio: bytes | None = None
        if isinstance(mensagem, MensagemRecebida) and mensagem.tipo == "audio":
            audio = await baixador.baixar(mensagem)
        resultado = await processador.executar(mensagem, audio=audio, origem=origem)
        if isinstance(resultado, Err):
            codigos = ",".join(erro.codigo for erro in resultado.erro)
            raise RuntimeError(f"processar_mensagem falhou: {codigos}")


async def limpar_estados_expirados(
    repositorio: RepositorioEstado, eventos: EventosPort, relogio: RelogioPort
) -> int:
    """Remove os estados vencidos e registra ``estado.expirado`` só com a contagem."""
    agora = relogio.agora()
    removidos = await repositorio.remover_expirados(agora)
    await eventos.registrar(
        EventoDominio(
            tipo=TipoEvento("estado.expirado"),
            usuario_id=None,
            ocorrido_em=agora,
            dados={"quantidade": removidos},
        )
    )
    return removidos


def registrar_limpeza_estados(
    app: App, repositorio: RepositorioEstado, eventos: EventosPort, relogio: RelogioPort
) -> None:
    """Registra a limpeza do TTL do estado, de hora em hora (a leitura já ignora expirado)."""

    async def limpar() -> int:
        return await limpar_estados_expirados(repositorio, eventos, relogio)

    registrar_limpeza_periodica(app, limpar)


def registrar_limpeza_periodica(app: App, limpar: Callable[[], Awaitable[int]]) -> None:
    """Registra a tarefa periódica de limpeza; ``limpar`` abre e fecha a própria sessão."""

    @app.periodic(cron=CRON_LIMPEZA)
    @app.task(name=NOME_TAREFA_LIMPEZA, queue="default")
    async def limpar_estados(timestamp: int) -> None:
        await limpar()


NOME_TAREFA_PROATIVA = "disparar_evento_proativo"


def desserializar_evento_proativo(
    carga: Mapping[str, JSONValue], disparado_em: datetime
) -> EventoProativo:
    """Reconstrói o evento a partir dos kwargs do job; valores inválidos são recusados."""

    def texto(chave: str) -> str:
        valor = carga.get(chave)
        if not isinstance(valor, str):
            raise ValueError(f"evento.invalido:{chave}")
        return valor

    bruto = carga.get("dados")
    if not isinstance(bruto, dict):
        raise ValueError("evento.invalido:dados")
    dados: dict[str, ValorEstado] = {}
    for chave, valor in bruto.items():
        if valor is not None and not isinstance(valor, str | int | bool):
            raise ValueError("evento.invalido:dados")
        dados[chave] = valor
    try:
        usuario_id = UsuarioId(UUID(texto("usuario_id")))
    except ValueError:
        raise ValueError("evento.invalido:usuario_id") from None
    estado: DadosEstado = dados
    return EventoProativo(
        id_evento=texto("id_evento"),
        usuario_id=usuario_id,
        fluxo=texto("fluxo"),
        tipo=texto("tipo"),
        dados=estado,
        disparado_em=disparado_em,
    )


def registrar_tarefa_proativa(
    app: App, processador: ProcessadorEntrada, relogio: RelogioPort | None = None
) -> None:
    """Registra ``disparar_evento_proativo``; a idempotência por ``id_evento`` é do processador."""

    @app.task(
        name=NOME_TAREFA_PROATIVA,
        queue="default",
        retry=RetryStrategy(max_attempts=3, wait=30),
    )
    async def disparar_evento_proativo(
        id_evento: str,
        usuario_id: str,
        fluxo: str,
        tipo: str,
        dados: dict[str, JSONValue],
    ) -> None:
        """Dispara o evento agendado no motor, direto no fluxo do evento."""
        agora = relogio.agora() if relogio is not None else datetime.now(UTC)
        evento = desserializar_evento_proativo(
            {
                "id_evento": id_evento,
                "usuario_id": usuario_id,
                "fluxo": fluxo,
                "tipo": tipo,
                "dados": dados,
            },
            agora,
        )
        resultado = await processador.executar(evento)
        if isinstance(resultado, Err):
            codigos = ",".join(erro.codigo for erro in resultado.erro)
            raise RuntimeError(f"disparar_evento_proativo falhou: {codigos}")
