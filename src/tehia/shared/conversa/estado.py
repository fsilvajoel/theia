from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok, Resultado

type ValorEstado = str | int | bool | None
type DadosEstado = Mapping[str, ValorEstado]
TTL_ESTADO: Final = timedelta(hours=24)


@dataclass(frozen=True, slots=True)
class EstadoConversa:
    usuario_id: UsuarioId
    fluxo: str
    passo: str
    dados: DadosEstado
    atualizado_em: datetime
    expira_em: datetime

    def expirado(self, agora: datetime) -> bool:
        return agora >= self.expira_em


def validar_dados(dados: DadosEstado) -> Resultado[DadosEstado, list[Erro]]:
    erros: list[Erro] = []

    for chave, valor in dados.items():
        if not isinstance(chave, str):
            erros.append(Erro("ESTADO_CHAVE_INVALIDA", "A chave do estado deve ser texto."))
        elif len(chave) > 40:
            erros.append(
                Erro("ESTADO_CHAVE_LONGA", "A chave do estado deve ter até 40 caracteres.")
            )

        if isinstance(valor, str):
            if len(valor) > 200:
                erros.append(
                    Erro("ESTADO_TEXTO_LONGO", "O texto do estado deve ter até 200 caracteres.")
                )
        elif not isinstance(valor, int | bool) and valor is not None:
            erros.append(
                Erro(
                    "ESTADO_TIPO_INVALIDO",
                    "O valor do estado deve ser texto, inteiro, booleano ou nulo.",
                )
            )

    if erros:
        return Err(erros)
    return Ok(dados)
