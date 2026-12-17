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
    LembretesTarefasPort,
)
from tehia.shared.resultado import Ok, Resultado

_INTERVALO_ADIADO: Final = timedelta(minutes=15)
_LIMITE_EXPIRACAO: Final = timedelta(hours=2)
_VALIDADE_PERGUNTA: Final = timedelta(hours=12)
# Folga normal de fila; acima disso o toque é uma recuperação de atraso.
_TOLERANCIA_ATRASO: Final = timedelta(minutes=5)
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
    """Cancela o próximo toque imediato e o respectivo adiado, se houver."""
    if toque >= TOQUES_MAXIMOS:
        return []
    proximo = toque + 1
    return [
        Cancelar(chave=f"lembrete.{tarefa_id}.{proximo}"),
        Cancelar(chave=f"lembrete.{tarefa_id}.{proximo}.adiado"),
    ]


def _ler_dados_toque(dados: DadosEstado) -> tuple[UUID, int, datetime | None] | None:
    """Lê e valida tarefa_id, toque e devido_em opcional dos dados do evento."""
    try:
        bruto_tarefa_id = dados["tarefa_id"]
        bruto_toque = dados["toque"]
        if not isinstance(bruto_tarefa_id, str):
            return None
        tarefa_id = UUID(bruto_tarefa_id)
        if not isinstance(bruto_toque, int) or isinstance(bruto_toque, bool):
            return None
        if bruto_toque < 1 or bruto_toque > TOQUES_MAXIMOS:
            return None
        bruto_devido_em = dados.get("devido_em")
        devido_em: datetime | None = None
        if bruto_devido_em is not None:
            if not isinstance(bruto_devido_em, str):
                return None
            devido_em = datetime.fromisoformat(bruto_devido_em)
            if devido_em.tzinfo is None:
                devido_em = devido_em.replace(tzinfo=UTC)
        return tarefa_id, bruto_toque, devido_em
    except (KeyError, ValueError):
        return None


class FluxoLembrete(FluxoPorPassos):
    """Toque de lembrete com respostas Fiz / Adiar 15 min / Hoje não, sem IA.

    Nunca salva nem limpa estado de conversa: só decide as ações do toque atual
    e da resposta à pergunta aberta.
    """

    nome: ClassVar[str] = "lembrete"
    passos: ClassVar[dict[str, str]] = {}

    def __init__(self, tarefas: LembretesTarefasPort, config: LeituraConfiguracaoPort) -> None:
        self._tarefas = tarefas
        self._config = config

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
        tarefa_id, toque, devido_em = lido
        pontualidade = classificar_atraso(devido_em, contexto.agora)
        if pontualidade is Pontualidade.EXPIRADO:
            return Ok([RegistrarEvento(TipoEvento(_TIPO_EXPIRADO), {"toque": toque})])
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
            await self._tarefas.concluir_lembrada(contexto.usuario.id, tarefa_id, agora)
            return Ok(
                [
                    *cancelar,
                    EnviarTexto(ChaveTexto(_TEXTO_FIZ)),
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
