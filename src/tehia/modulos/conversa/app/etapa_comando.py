"""Etapa 2 do roteador: comandos de mensagem inteira (APAGAR, PAUSAR, VOLTAR, AJUDA)."""

import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar, Final

from tehia.modulos.conversa.app.etapas import ConfiguracaoPort, Decisao, _iniciar
from tehia.modulos.conversa.app.registro import RegistroFluxos
from tehia.shared.conversa.acoes import ChaveTexto, EnviarTexto
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import EstadoConversa
from tehia.shared.portas.canal import MensagemRecebida

# Tabela padrão (palavra normalizada -> nome do fluxo) para a composição passar ao registro.
COMANDOS_PADRAO: Final[Mapping[str, str]] = MappingProxyType(
    {
        "apagar": "apagar",
        "pausar": "pausar",
        "parar": "pausar",
        "voltar": "voltar",
        "ajuda": "ajuda",
        "peso": "peso",
    }
)

_VOLTAR: Final = "voltar"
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


@dataclass(frozen=True, slots=True)
class EtapaComando:
    """Só vale se a mensagem inteira normalizada for uma palavra da tabela."""

    nome: ClassVar[str] = "comando"

    registro: RegistroFluxos
    config: ConfiguracaoPort | None = None

    async def aplicar(
        self, entrada: Entrada, estado: EstadoConversa | None, contexto: Contexto
    ) -> Decisao | None:
        if not isinstance(entrada, MensagemRecebida):
            return None
        nome = self.registro.comandos.get(normalizar_comando(entrada.texto))
        if nome is None:
            return None
        if nome == _VOLTAR and contexto.usuario.status in ("novo", "em_cadastro"):
            # Sem cadastro não há o que retomar: VOLTAR (re)começa o cadastro.
            cadastro = self.config.get("fluxo_cadastro") if self.config is not None else None
            nome = cadastro or "onboarding"
        fluxo = self.registro.obter(nome)
        if fluxo is None:
            return Decisao(etapa="comando", acoes=[EnviarTexto(ChaveTexto("geral.em_breve"))])
        return await _iniciar(fluxo, entrada, contexto, "comando", nome)
