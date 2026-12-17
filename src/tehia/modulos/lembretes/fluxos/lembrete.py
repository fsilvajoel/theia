"""Fluxo de lembrete: toque com respostas Fiz, Adiar 15 min e Hoje não."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import ClassVar, Final
from uuid import UUID

from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    Cancelar,
    ChaveTexto,
    EnviarTexto,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada, EventoProativo
from tehia.shared.conversa.estado import DadosEstado
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.lembretes import (
    TETO_SEM_RESPOSTA,
    TOQUES_MAXIMOS,
    CompletionProgress,
    ConclusaoPorLembretePort,
    LembretesTarefasPort,
    PedidoConclusao,
)
from tehia.shared.resultado import Ok, Resultado

_INTERVALO_ADIADO: Final = timedelta(minutes=15)
_LIMITE_EXPIRACAO: Final = timedelta(hours=2)
_VALIDADE_PERGUNTA: Final = timedelta(hours=12)
# Folga normal de fila; acima disso o toque é uma recuperação de atraso.
_TOLERANCIA_ATRASO: Final = timedelta(minutes=5)
# Quantas vezes um toque atrasado pode trocar de vaga (nova indisponibilidade).
_RESERVAS_MAXIMAS: Final = 2
_CHAVE_ESPACAMENTO: Final = "lembrete.espacamento_recuperacao_minutos"
_INTERVALO_NORMAL_MINUTOS: Final = 30


class Pontualidade(StrEnum):
    NO_HORARIO = "no_horario"
    RECUPERADO = "recuperado"
    EXPIRADO = "expirado"


def classificar_atraso(devido_em: datetime | None, agora: datetime) -> Pontualidade:
    """Compara o horário original devido com o relógio do worker (até 2 h ainda vale)."""
    if devido_em is None or agora - devido_em <= _TOLERANCIA_ATRASO:
        return Pontualidade.NO_HORARIO
    if agora - devido_em <= _LIMITE_EXPIRACAO:
        return Pontualidade.RECUPERADO
    return Pontualidade.EXPIRADO


@dataclass(frozen=True, slots=True)
class ProximoToque:
    """Informações para agendar o próximo toque (função pura, sem datetime.min)."""

    toque: int
    intervalo_minutos: int


def calcular_proximo_toque(
    toque_atual: int,
    sem_resposta_consecutivas: int,
    intervalo_reduzido_minutos: int | None,
) -> ProximoToque | None:
    """Calcula o próximo toque e intervalo (função pura, sem side effects).

    - Se ``toque_atual >= TOQUES_MAXIMOS``: devolve ``None`` (sem próximo toque).
    - Se ``sem_resposta_consecutivas >= TETO_SEM_RESPOSTA`` e ``intervalo_reduzido_minutos``
      for válido (> 30): usa o intervalo reduzido.
    - Caso contrário: usa o intervalo normal de 30 minutos.
    """
    if toque_atual >= TOQUES_MAXIMOS:
        return None
    proximo_toque = toque_atual + 1
    if (
        sem_resposta_consecutivas >= TETO_SEM_RESPOSTA
        and intervalo_reduzido_minutos is not None
        and intervalo_reduzido_minutos > _INTERVALO_NORMAL_MINUTOS
    ):
        intervalo = intervalo_reduzido_minutos
    else:
        intervalo = _INTERVALO_NORMAL_MINUTOS
    return ProximoToque(toque=proximo_toque, intervalo_minutos=intervalo)


_TIPO_TOQUE = "lembrete.toque"
_TIPO_INVALIDO = "lembrete.invalido"
_TIPO_EXPIRADO = "lembrete.expirado"
_TIPO_RECUPERACAO_DESATIVADA = "lembrete.recuperacao_desativada"
_TIPO_RECUPERACAO_ADIADA = "lembrete.recuperacao_adiada"
_TIPO_DESCARTADO = "lembrete.descartado"
_TIPO_ENVIADO = "lembrete.enviado"
_TIPO_RESPONDIDO = "lembrete.respondido"
_TIPO_RITMO_REDUZIDO = "lembrete.ritmo_reduzido"
_TIPO_RITMO_SEM_PARAMETRO = "lembrete.ritmo_sem_parametro"

_OPCAO_FIZ = "lembrete.opcao_fiz"
_OPCAO_ADIADO = "lembrete.opcao_adiar"
_OPCAO_HOJE_NAO = "lembrete.opcao_hoje_nao"

_TEXTO_ATRASADO = "lembrete.toque_atrasado"
_TEXTO_NADA_PENDENTE = "lembrete.nada_pendente"
_TEXTO_FIZ = "lembrete.fiz"
_PROGRESS_TEXT = "pontuacao.progresso"
_STREAK_RESTORED_TEXT = "pontuacao.resgate_concluido"
_TEXTO_ADIADO = "lembrete.adiado"
_TEXTO_SEM_MAIS_TOQUES = "lembrete.sem_mais_toques"
_TEXTO_HOJE_NAO = "lembrete.hoje_nao"


def _escolha_opcao(entrada: RespostaOpcao) -> str | None:
    """Interpreta a escolha numerada (1/2/3) da resposta com opções."""
    candidatos = (entrada.opcao_id.strip(), entrada.texto.strip())
    for candidato in candidatos:
        if candidato in {"1", "2", "3"}:
            return candidato
    return None


def _cancelar_futuros(tarefa_id: UUID, toque: int) -> list[Cancelar]:
    """Cancela todas as chaves que o fluxo pode ter pendentes para o próximo toque.

    Os toques são encadeados, então nunca há job além de ``toque + 1``.
    """
    if toque >= TOQUES_MAXIMOS:
        return []
    base = f"lembrete.{tarefa_id}.{toque + 1}"
    sufixos = ["", ".adiado"]
    sufixos += [f".recuperado{n}" for n in range(1, _RESERVAS_MAXIMAS + 1)]
    return [Cancelar(chave=base + sufixo) for sufixo in sufixos]


class ConclusaoSemPontos:
    """Padrão sem pontuação (testes): só conclui a tarefa. A produção usa a versão com pontos."""

    def __init__(self, tarefas: LembretesTarefasPort) -> None:
        self._tarefas = tarefas

    async def concluir(self, pedido: PedidoConclusao) -> CompletionProgress | None:
        await self._tarefas.concluir_lembrada(pedido.usuario_id, pedido.tarefa_id, pedido.agora)
        return None


def _done_messages(progress: CompletionProgress | None) -> list[Acao]:
    if progress is None:
        return [EnviarTexto(ChaveTexto(_TEXTO_FIZ))]
    messages: list[Acao] = [
        EnviarTexto(
            ChaveTexto(_PROGRESS_TEXT),
            variaveis={"pontos": str(progress.day_points), "meta": str(progress.day_goal)},
        )
    ]
    if progress.streak_restored:
        messages.append(EnviarTexto(ChaveTexto(_STREAK_RESTORED_TEXT)))
    return messages


@dataclass(frozen=True, slots=True)
class _DadosToque:
    tarefa_id: UUID
    toque: int
    devido_em: datetime | None  # horário original
    vaga_em: datetime | None  # vaga reservada para recuperação
    reservas: int


def _ler_instante(bruto: object) -> datetime | None:
    if bruto is None:
        return None
    if not isinstance(bruto, str):
        raise ValueError("instante inválido")
    instante = datetime.fromisoformat(bruto)
    return instante if instante.tzinfo else instante.replace(tzinfo=UTC)


def _ler_dados_toque(dados: DadosEstado) -> _DadosToque | None:
    """Lê e valida os dados do job de toque."""
    try:
        bruto_tarefa_id = dados["tarefa_id"]
        toque = dados["toque"]
        reservas = dados.get("reservas", 0)
        if not isinstance(bruto_tarefa_id, str):
            return None
        if not isinstance(toque, int) or isinstance(toque, bool):
            return None
        if toque < 1 or toque > TOQUES_MAXIMOS or not isinstance(reservas, int):
            return None
        return _DadosToque(
            tarefa_id=UUID(bruto_tarefa_id),
            toque=toque,
            devido_em=_ler_instante(dados.get("devido_em")),
            vaga_em=_ler_instante(dados.get("vaga_em")),
            reservas=reservas,
        )
    except (KeyError, ValueError):
        return None


class FluxoLembrete(FluxoPorPassos):
    """Toque de lembrete com respostas Fiz / Adiar 15 min / Hoje não, sem IA.

    Nunca salva nem limpa estado de conversa: só decide as ações do toque atual
    e da resposta à pergunta aberta.
    """

    nome: ClassVar[str] = "lembrete"
    passos: ClassVar[dict[str, str]] = {}

    def __init__(
        self,
        tarefas: LembretesTarefasPort,
        config: LeituraConfiguracaoPort,
        conclusao: ConclusaoPorLembretePort | None = None,
    ) -> None:
        self._tarefas = tarefas
        self._config = config
        self._conclusao = conclusao or ConclusaoSemPontos(tarefas)

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if isinstance(entrada, EventoProativo):
            return await self._iniciar_toque(entrada, contexto)
        if isinstance(entrada, RespostaOpcao):
            return await self._responder_opcao(entrada, contexto)
        return Ok([])

    async def _iniciar_toque(
        self, evento: EventoProativo, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        if evento.tipo != _TIPO_TOQUE:
            return Ok([RegistrarEvento(TipoEvento(_TIPO_INVALIDO))])
        lido = _ler_dados_toque(evento.dados)
        if lido is None:
            return Ok([RegistrarEvento(TipoEvento(_TIPO_INVALIDO))])
        tarefa_id, toque = lido.tarefa_id, lido.toque
        pontualidade = classificar_atraso(lido.devido_em, contexto.agora)
        if pontualidade is Pontualidade.EXPIRADO:
            return Ok([RegistrarEvento(TipoEvento(_TIPO_EXPIRADO), {"toque": toque})])
        if pontualidade is Pontualidade.RECUPERADO:
            adiamento = await self._espacar_recuperacao(lido, contexto)
            if adiamento is not None:
                return Ok(adiamento)
        texto = await self._tarefas.registrar_toque(
            contexto.usuario.id, tarefa_id, toque, contexto.agora
        )
        if texto is None:
            return Ok([RegistrarEvento(TipoEvento(_TIPO_DESCARTADO), {"toque": toque})])
        # Conta ocorrências consecutivas ENCERRADAS sem resposta, excluindo a tarefa atual
        sem_resposta = await self._tarefas.contar_sem_resposta_consecutivas(
            contexto.usuario.id, tarefa_id, contexto.agora
        )
        # Lê o parâmetro de intervalo reduzido da configuração
        intervalo_reduzido_str = self._config.get("lembrete.intervalo_reduzido_minutos")
        intervalo_reduzido_minutos: int | None = None
        if intervalo_reduzido_str is not None:
            try:
                intervalo_reduzido_minutos = int(intervalo_reduzido_str)
            except ValueError:
                intervalo_reduzido_minutos = None
        recuperado = pontualidade is Pontualidade.RECUPERADO
        pergunta = self.perguntar(
            ChaveTexto(_TEXTO_ATRASADO if recuperado else f"lembrete.toque_{toque}"),
            (
                ChaveTexto(_OPCAO_FIZ),
                ChaveTexto(_OPCAO_ADIADO),
                ChaveTexto(_OPCAO_HOJE_NAO),
            ),
            contexto,
            _VALIDADE_PERGUNTA,
        )
        com_variaveis = replace(pergunta, variaveis={"tarefa": texto})
        acoes: list[Acao] = [
            com_variaveis,
            RegistrarEvento(TipoEvento(_TIPO_ENVIADO), {"toque": toque, "recuperado": recuperado}),
        ]
        if toque < TOQUES_MAXIMOS:
            proximo = calcular_proximo_toque(
                toque_atual=toque,
                sem_resposta_consecutivas=sem_resposta,
                intervalo_reduzido_minutos=intervalo_reduzido_minutos,
            )
            if proximo is not None:
                intervalo_minutos = proximo.intervalo_minutos
                # O evento deixa visível à operação a redução ou a falta do parâmetro.
                if sem_resposta >= TETO_SEM_RESPOSTA:
                    dados: dict[str, str | int | bool] = {
                        "toque": toque,
                        "sem_resposta_consecutivas": sem_resposta,
                    }
                    tipo = _TIPO_RITMO_SEM_PARAMETRO
                    if intervalo_minutos > _INTERVALO_NORMAL_MINUTOS:
                        tipo = _TIPO_RITMO_REDUZIDO
                        dados["intervalo_minutos"] = intervalo_minutos
                    acoes.append(RegistrarEvento(TipoEvento(tipo), dados))
                quando = contexto.agora + timedelta(minutes=intervalo_minutos)
                acoes.append(
                    Agendar(
                        chave=f"lembrete.{tarefa_id}.{proximo.toque}",
                        quando=quando,
                        fluxo=self.nome,
                        tipo=_TIPO_TOQUE,
                        dados={
                            "tarefa_id": str(tarefa_id),
                            "toque": proximo.toque,
                            "devido_em": quando.isoformat(),
                        },
                    )
                )
        return Ok(acoes)

    async def _espacar_recuperacao(
        self, lido: _DadosToque, contexto: Contexto
    ) -> list[Acao] | None:
        """``None``: enviar agora. Caso contrário, as ações que substituem o envio."""
        if lido.devido_em is None:
            return None
        if lido.vaga_em is not None and contexto.agora - lido.vaga_em <= _TOLERANCIA_ATRASO:
            return None
        dados: dict[str, str | int | bool] = {"toque": lido.toque}
        espacamento = self._espacamento_recuperacao()
        if espacamento is None:
            return [RegistrarEvento(TipoEvento(_TIPO_RECUPERACAO_DESATIVADA), dados)]
        if lido.reservas >= _RESERVAS_MAXIMAS:
            return [RegistrarEvento(TipoEvento(_TIPO_EXPIRADO), dados)]
        limite = lido.devido_em + _LIMITE_EXPIRACAO
        vaga = await self._tarefas.reservar_recuperacao(
            contexto.usuario.id, lido.tarefa_id, lido.toque, contexto.agora, espacamento, limite
        )
        if vaga is None:
            return [RegistrarEvento(TipoEvento(_TIPO_DESCARTADO), dados)]
        if vaga > limite:
            return [RegistrarEvento(TipoEvento(_TIPO_EXPIRADO), dados)]
        if vaga <= contexto.agora:
            return None
        reservas = lido.reservas + 1
        return [
            Agendar(
                chave=f"lembrete.{lido.tarefa_id}.{lido.toque}.recuperado{reservas}",
                quando=vaga,
                fluxo=self.nome,
                tipo=_TIPO_TOQUE,
                dados={
                    "tarefa_id": str(lido.tarefa_id),
                    "toque": lido.toque,
                    "devido_em": lido.devido_em.isoformat(),
                    "vaga_em": vaga.isoformat(),
                    "reservas": reservas,
                },
            ),
            RegistrarEvento(TipoEvento(_TIPO_RECUPERACAO_ADIADA), dados),
        ]

    def _espacamento_recuperacao(self) -> timedelta | None:
        """Sem valor inteiro positivo a recuperação fica desativada (nunca em rajada)."""
        bruto = self._config.get(_CHAVE_ESPACAMENTO)
        if bruto is None or not bruto.strip().isdecimal() or int(bruto) <= 0:
            return None
        return timedelta(minutes=int(bruto))

    async def _responder_opcao(
        self, entrada: RespostaOpcao, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        escolha = _escolha_opcao(entrada)
        lembrete = await self._tarefas.lembrete_recente(contexto.usuario.id)
        if lembrete is None:
            return Ok([EnviarTexto(ChaveTexto(_TEXTO_NADA_PENDENTE))])
        if escolha is None:
            return Ok([])
        tarefa_id = lembrete.tarefa_id
        toque = lembrete.toque
        agora = contexto.agora
        cancelar = _cancelar_futuros(tarefa_id, toque)
        # Registra a resposta para zerar a sequência sem resposta
        await self._tarefas.registrar_resposta(contexto.usuario.id, tarefa_id, agora)
        if escolha == "1":
            progress = await self._conclusao.concluir(
                PedidoConclusao(
                    usuario_id=contexto.usuario.id,
                    tarefa_id=tarefa_id,
                    fuso=contexto.usuario.fuso,
                    mensagem_id=contexto.id_entrada,
                    agora=agora,
                )
            )
            return Ok(
                [
                    *cancelar,
                    *_done_messages(progress),
                    RegistrarEvento(
                        TipoEvento(_TIPO_RESPONDIDO), {"resposta": "fiz", "toque": toque}
                    ),
                ]
            )
        if escolha == "2":
            if toque < TOQUES_MAXIMOS:
                quando = agora + _INTERVALO_ADIADO
                return Ok(
                    [
                        *cancelar,
                        Agendar(
                            chave=f"lembrete.{tarefa_id}.{toque + 1}.adiado",
                            quando=quando,
                            fluxo=self.nome,
                            tipo=_TIPO_TOQUE,
                            dados={
                                "tarefa_id": str(tarefa_id),
                                "toque": toque + 1,
                                "devido_em": quando.isoformat(),
                            },
                        ),
                        EnviarTexto(ChaveTexto(_TEXTO_ADIADO)),
                        RegistrarEvento(
                            TipoEvento(_TIPO_RESPONDIDO),
                            {"resposta": "adiar", "toque": toque},
                        ),
                    ]
                )
            return Ok(
                [
                    EnviarTexto(ChaveTexto(_TEXTO_SEM_MAIS_TOQUES)),
                    RegistrarEvento(
                        TipoEvento(_TIPO_RESPONDIDO),
                        {"resposta": "adiar", "toque": toque},
                    ),
                ]
            )
        await self._tarefas.encerrar_toques(contexto.usuario.id, tarefa_id)
        return Ok(
            [
                *cancelar,
                EnviarTexto(ChaveTexto(_TEXTO_HOJE_NAO)),
                RegistrarEvento(
                    TipoEvento(_TIPO_RESPONDIDO),
                    {"resposta": "hoje_nao", "toque": toque},
                ),
            ]
        )
