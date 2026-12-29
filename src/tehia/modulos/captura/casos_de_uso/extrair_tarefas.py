"""Caso de uso ExtrairTarefas: texto livre vira tarefas validadas via IA.

Pseudonimiza antes de enviar, valida a resposta com o schema de extração e
tenta mais uma vez se ela vier inválida. Respeita um limite diário de
extrações por pessoa e registra o custo sem o texto do usuário. Erro ou
limite viram ``Err``: o fluxo responde "não consegui entender".

Com uma lista pendente, a IA revisa a lista em vez de extrair do zero.

A IA devolve um objeto (``IAPort``); a lista de tarefas vem na chave ``tarefas``.
O contador diário fica em memória (zera ao reiniciar o processo).
"""

from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol
from zoneinfo import ZoneInfo

import structlog

from tehia.modulos.captura.dominio.pseudonimizar import (
    VERSAO_PROMPT,
    VERSAO_PROMPT_REVISAO,
    renderizar_prompt,
)
from tehia.modulos.captura.dominio.schema_extracao import TarefaExtraida, validar_extracao
from tehia.shared.conversa.acoes import TipoEvento
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.ia import CODIGO_IA_INDISPONIVEL, IAPort
from tehia.shared.portas.relogio import RelogioPort
from tehia.shared.resultado import Err, Ok, Resultado

_log = structlog.get_logger()

CHAVE_LIMITE_DIARIO = "captura.ia_limite_diario"
LIMITE_PADRAO = 20  # suposição: Joel ainda não confirmou o valor
FUSO_PADRAO = "America/Sao_Paulo"
MAXIMO_TENTATIVAS = 2
# A IA respondeu, mas fora do formato: vale pedir de novo.
_RESPOSTA_MALFORMADA = frozenset({"json_invalido", "resposta_invalida"})

_EVENTO_CUSTO = TipoEvento("captura.ia_chamada")
_EVENTO_LIMITE = TipoEvento("captura.ia_limite")

_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {"tarefas": {"type": "array", "maxItems": 10}},
    "required": ["tarefas"],
}


class LeituraConfiguracaoPort(Protocol):
    """Leitura de config (subconjunto de ``ConfiguracaoPort``, que importa pydantic)."""

    def get(self, chave: str) -> str | None: ...


class ExtrairTarefas:
    def __init__(
        self,
        ia: IAPort,
        config: LeituraConfiguracaoPort,
        eventos: EventosPort,
        relogio: RelogioPort,
        fuso: str = FUSO_PADRAO,
    ) -> None:
        self._ia = ia
        self._config = config
        self._eventos = eventos
        self._relogio = relogio
        self._fuso = fuso
        self._usos: dict[tuple[UsuarioId, date], int] = {}

    def _limite(self) -> int:
        bruto = self._config.get(CHAVE_LIMITE_DIARIO)
        if bruto is None:
            return LIMITE_PADRAO
        try:
            valor = int(bruto)
        except ValueError:
            return LIMITE_PADRAO
        return valor if valor >= 0 else LIMITE_PADRAO

    async def _evento(
        self,
        tipo: TipoEvento,
        usuario: UsuarioId,
        agora: datetime,
        tentativas: int,
        ok: bool,
        versao: str,
    ) -> None:
        await self._eventos.registrar(
            EventoDominio(
                tipo=tipo,
                usuario_id=usuario,
                ocorrido_em=agora,
                dados={"tentativas": tentativas, "ok": ok, "prompt": versao},
            )
        )

    async def executar(
        self,
        usuario_id: UsuarioId,
        texto: str,
        agora: datetime | None = None,
        pendentes: Sequence[TarefaExtraida] = (),
    ) -> Resultado[list[TarefaExtraida], Erro]:
        """Extrai tarefas; ``agora`` é a referência de tempo do prompt.

        Sem ``agora``, a referência é o relógio do processamento. Mensagem
        encaminhada passa a sua ``recebida_em``: assim "amanhã" vale para o
        momento em que o texto chegou, não para o de processar. Limite diário
        e eventos seguem o relógio do processamento.

        Com ``pendentes``, devolve a lista completa revisada pela mensagem. Nesse
        caso um item inválido invalida a resposta inteira, para que nenhuma
        tarefa da lista suma em silêncio.
        """
        versao = VERSAO_PROMPT_REVISAO if pendentes else VERSAO_PROMPT
        zona = ZoneInfo(self._fuso)
        processamento = self._relogio.agora().astimezone(zona)
        referencia = processamento if agora is None else agora
        if referencia.tzinfo is None or referencia.utcoffset() is None:
            referencia = referencia.replace(tzinfo=zona)
        referencia = referencia.astimezone(zona)
        chave = (usuario_id, processamento.date())
        if self._usos.get(chave, 0) >= self._limite():
            await self._evento(_EVENTO_LIMITE, usuario_id, processamento, 0, False, versao)
            return Err(Erro("captura.limite_diario", "Limite diário de extrações atingido."))

        prompt = renderizar_prompt(texto, referencia, self._fuso, pendentes)
        self._usos[chave] = self._usos.get(chave, 0) + 1
        tentativas = 0
        resultado: Resultado[list[TarefaExtraida], Erro] = Err(
            Erro("captura.extracao_invalida", "A IA não devolveu tarefas válidas.")
        )
        while tentativas < MAXIMO_TENTATIVAS:
            tentativas += 1
            resposta = self._ia.completar(prompt, _SCHEMA)
            if isinstance(resposta, Err) and resposta.erro.codigo == CODIGO_IA_INDISPONIVEL:
                # Sem chave nenhuma chamada saiu: não consome o limite nem grava custo.
                self._usos[chave] -= 1
                return Err(Erro("captura.ia_indisponivel", "A IA não está configurada."))
            if isinstance(resposta, Err):
                resultado = Err(Erro("captura.ia_falhou", "A IA não respondeu."))
                if resposta.erro.codigo in _RESPOSTA_MALFORMADA:
                    continue
                break
            bruto = resposta.valor.get("tarefas")
            if isinstance(bruto, list) and not bruto:
                # Lista vazia válida (saudação, pedido sem tarefa): não adianta retentar.
                resultado = Ok([])
                break
            tarefas, motivos = validar_extracao(bruto)
            if tarefas and not (pendentes and motivos):
                resultado = Ok(tarefas)
                break
            # Só o código e a tentativa: os motivos podem citar o que a pessoa escreveu.
            _log.warning("ia.fora_formato", codigo="tarefas_invalidas", tentativa=tentativas)
        await self._evento(
            _EVENTO_CUSTO,
            usuario_id,
            processamento,
            tentativas,
            isinstance(resultado, Ok),
            versao,
        )
        return resultado
