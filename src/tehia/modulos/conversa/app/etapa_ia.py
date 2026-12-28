"""Etapa 5 do roteador: a IA classifica a intenção só como último recurso."""

import asyncio
from dataclasses import dataclass
from typing import ClassVar

from tehia.modulos.conversa.app.etapas import ConfiguracaoPort, Decisao, _iniciar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import (
    ChaveTexto,
    EnviarTexto,
    RegistrarEvento,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.conversa.whatsapp_link import LINK_FLOW
from tehia.shared.portas.canal import MensagemRecebida
from tehia.shared.portas.ia import IAPort
from tehia.shared.resultado import Ok

FLAG = "roteamento_ia_ativo"
# Só o comando exato entra nestes fluxos: a IA não os recebe e, se os devolver, são ignorados.
_COMMAND_ONLY = frozenset({"desafio", "progresso", LINK_FLOW})


@dataclass(frozen=True, slots=True)
class EtapaIA:
    """Pede à IA um fluxo da lista registrada; qualquer falha vira ``fluxo_padrao``.

    O evento ``ia.roteamento`` leva só nomes de fluxo e o motivo, nunca o texto.
    """

    nome: ClassVar[str] = "ia"

    registro: RegistroFluxos
    config: ConfiguracaoPort
    ia: IAPort
    timeout_s: float = 3.0

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not contexto.flags.get(FLAG, False):
            return None
        if not isinstance(entrada, MensagemRecebida):
            return None
        intencoes = tuple(n for n in self.registro.nomes if n not in _COMMAND_ONLY)
        padrao = self.config.get("fluxo_padrao") or "captura"
        escolhido, motivo = await self._classificar(entrada.texto, intencoes)
        destino = escolhido if escolhido is not None else padrao
        evento = RegistrarEvento(
            TipoEvento("ia.roteamento"),
            {"fluxo": destino, "motivo": motivo},
        )
        fluxo = self.registro.obter(destino)
        if fluxo is None:
            return Decisao(etapa="ia", acoes=[EnviarTexto(ChaveTexto("geral.nao_entendi")), evento])
        decisao = await _iniciar(fluxo, entrada, contexto, "ia", destino)
        return Decisao(etapa="ia", acoes=[*decisao.acoes, evento])

    async def _classificar(self, texto: str, intencoes: tuple[str, ...]) -> tuple[str | None, str]:
        try:
            resultado = await asyncio.wait_for(
                asyncio.to_thread(self.ia.classificar_intencao, texto, intencoes),
                timeout=self.timeout_s,
            )
        except TimeoutError:
            return None, "timeout"
        except Exception:
            return None, "erro"
        if not isinstance(resultado, Ok):
            return None, "erro"
        if resultado.valor not in intencoes:
            return None, "fora_da_lista"
        return resultado.valor, "ia"
