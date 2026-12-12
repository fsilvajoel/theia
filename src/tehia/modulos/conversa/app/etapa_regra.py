"""Etapa 4 do roteador: regras regex do registro, em ordem; a primeira que casa vence."""

from dataclasses import dataclass
from typing import ClassVar

from tehia.modulos.conversa.app.etapa_comando import normalizar_texto
from tehia.modulos.conversa.app.etapas import Decisao, _iniciar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.portas.canal import MensagemRecebida


@dataclass(frozen=True, slots=True)
class EtapaRegra:
    """Casa o texto normalizado (minúsculas, sem acento) com cada regra, na ordem."""

    nome: ClassVar[str] = "regra"

    registro: RegistroFluxos

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida):
            return None
        texto = normalizar_texto(entrada.texto)
        for padrao, nome in self.registro.regras:
            if padrao.search(texto) is None:
                continue
            fluxo = self.registro.obter(nome)
            if fluxo is None:
                return Decisao(etapa="regra", acoes=[EnviarTexto(ChaveTexto("geral.em_breve"))])
            return await _iniciar(fluxo, entrada, contexto, "regra", nome)
        return None
