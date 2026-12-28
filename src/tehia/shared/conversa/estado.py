from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.resultado import Err, Ok, Resultado

ValorEstado = str | int | bool | None
DadosEstado = Mapping[str, ValorEstado]
TTL_ESTADO: Final = timedelta(hours=24)
# Chave em ``dados``: o passo atual espera um número digitado (ex.: item de uma lista),
# que por isso não pode responder a uma pergunta com opções ainda aberta.
ESPERA_NUMERO: Final = "espera_numero"
# Chave em ``dados``: o passo atual espera um "sim" ou "não", que a etapa de ack não deve engolir.
AWAITS_CONFIRMATION: Final = "espera_confirmacao"
# Chave em ``dados``: o estado só guarda o contexto de uma pergunta com opções; texto livre
# segue o caminho normal, como se não houvesse estado.
PASSIVE: Final = "estado_passivo"
# Chave em ``dados``: a lista foi só consultada (LISTA), sem pergunta pendente.
LISTED: Final = "so_listou"


@dataclass(frozen=True, slots=True)
class EstadoConversa:
    usuario_id: UsuarioId
    fluxo: str
    passo: str
    dados: DadosEstado
    atualizado_em: datetime
    expira_em: datetime  # atualizado_em + TTL_ESTADO; renovado a cada SalvarEstado

    def expirado(self, agora: datetime) -> bool:
        """Devolve True somente quando ``agora`` atinge ou passa ``expira_em``."""
        return agora >= self.expira_em


def validar_dados(dados: DadosEstado) -> Resultado[DadosEstado, list[Erro]]:
    """Reúne todos os erros de ``dados`` em uma única lista.

    Regras: chave com no máximo 40 caracteres, texto com no máximo 200
    caracteres e valor do tipo str, int, bool ou None. Nunca devolve
    apenas o primeiro erro encontrado.
    """
    erros: list[Erro] = []

    for chave_bruta, valor_bruto in dados.items():
        chave: object = chave_bruta
        valor: object = valor_bruto

        if not isinstance(chave, str):
            erros.append(
                Erro(
                    codigo="estado.chave_invalida",
                    mensagem="A chave do estado deve ser um texto.",
                )
            )
        elif len(chave) > 40:
            erros.append(
                Erro(
                    codigo="estado.chave_muito_longa",
                    mensagem=f"A chave '{chave}' passa de 40 caracteres.",
                )
            )

        if isinstance(valor, str):
            if len(valor) > 200:
                erros.append(
                    Erro(
                        codigo="estado.valor_muito_longo",
                        mensagem="Um texto do estado passa de 200 caracteres.",
                    )
                )
        elif valor is None or isinstance(valor, int):
            # bool é subclasse de int e também é aceito.
            pass
        else:
            erros.append(
                Erro(
                    codigo="estado.tipo_invalido",
                    mensagem="Um valor do estado tem um tipo não permitido.",
                )
            )

    if erros:
        return Err(erros)

    return Ok(dados)
