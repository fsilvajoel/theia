from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import ClassVar, Final
from uuid import UUID

from tehia.shared.conversa.acoes import Acao, ChaveTexto, EnviarTexto, LimparEstado
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.entrada import Entrada
from tehia.shared.conversa.estado import ESPERA_NUMERO, DadosEstado, EstadoConversa
from tehia.shared.conversa.maquina import FluxoPorPassos
from tehia.shared.erros import Erro
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.portas.tarefas import AlterarPeso, ListarPendentes, TarefaPendente
from tehia.shared.resultado import Err, Ok, Resultado

_SEM_TAREFA = ChaveTexto("comandos.peso.sem_tarefa")
_PERGUNTA_TAREFA = ChaveTexto("comandos.peso.pergunta_tarefa")
_PERGUNTA_PESO = ChaveTexto("comandos.peso.pergunta_peso")
_CONFIRMADO = ChaveTexto("comandos.peso.confirmado")
_CANCELADO = ChaveTexto("comandos.peso.cancelado")
_INDISPONIVEL = ChaveTexto("comandos.peso.indisponivel")
_VALIDADE: Final = timedelta(hours=1)
_CANCELAR: Final = "cancelar"
_ROTULOS: Final[Mapping[int, str]] = {
    PesoTarefa.LEVE: "leve",
    PesoTarefa.MEDIA: "média",
    PesoTarefa.CRITICA: "crítica",
}
_PESOS: Final[Mapping[str, PesoTarefa]] = {str(int(peso)): peso for peso in PesoTarefa}
# Teto do texto de um valor de estado.
_DESCRICAO_MAXIMA: Final = 200


class FluxoPeso(FluxoPorPassos):
    """PESO: lista as pendentes, lê o número da tarefa e depois o novo peso (1, 3 ou 5).

    As duas perguntas vão por texto: numa enquete o número 3 seria a terceira
    opção, e aqui ele é o peso. O estado guarda os ids na ordem listada, para
    o número valer mesmo que a lista do banco mude no meio do caminho.
    """

    nome: ClassVar[str] = "peso"
    passos: ClassVar[Mapping[str, str]] = {"tarefa": "_passo_tarefa", "valor": "_passo_valor"}

    def __init__(self, listar: ListarPendentes, alterar: AlterarPeso) -> None:
        self._listar = listar
        self._alterar = alterar

    async def iniciar(
        self, entrada: Entrada, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        pendentes = await self._listar(contexto.usuario.id)
        if not pendentes:
            return Ok([EnviarTexto(_SEM_TAREFA)])
        dados = _empacotar(pendentes, contexto.agora + _VALIDADE)
        return Ok(self._perguntar_tarefa(dados))

    def _perguntar_tarefa(self, dados: DadosEstado) -> list[Acao]:
        linhas: list[str] = []
        for i in range(_total(dados)):
            peso = dados[f"t{i}_p"]
            rotulo = _ROTULOS.get(peso, "") if isinstance(peso, int) else ""
            linhas.append(f"{i + 1}. {dados[f't{i}_d']} ({rotulo})")
        return [
            EnviarTexto(_PERGUNTA_TAREFA, {"resumo": "\n".join(linhas)}),
            self.salvar("tarefa", dados),
        ]

    def _perguntar_peso(self, dados: DadosEstado, indice: int) -> list[Acao]:
        return [
            EnviarTexto(_PERGUNTA_PESO, {"tarefa": str(dados[f"t{indice}_d"])}),
            self.salvar("valor", {**dados, "escolhida": indice}),
        ]

    async def _passo_tarefa(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = _texto(entrada)
        saida = _saida(texto, estado, contexto)
        if saida is not None:
            return Ok(saida)
        total = _total(estado.dados)
        indice = next((i for i in range(total) if texto == str(i + 1)), None)
        if indice is None:
            return Ok(self._perguntar_tarefa(estado.dados))
        return Ok(self._perguntar_peso(estado.dados, indice))

    async def _passo_valor(
        self, entrada: Entrada, estado: EstadoConversa, contexto: Contexto
    ) -> Resultado[list[Acao], list[Erro]]:
        texto = _texto(entrada)
        saida = _saida(texto, estado, contexto)
        if saida is not None:
            return Ok(saida)
        indice = estado.dados.get("escolhida")
        if not isinstance(indice, int):
            return Ok([EnviarTexto(_INDISPONIVEL), LimparEstado()])
        peso = _PESOS.get(texto)
        if peso is None:
            return Ok(self._perguntar_peso(estado.dados, indice))
        tarefa_id = UUID(str(estado.dados[f"t{indice}_id"]))
        resultado = await self._alterar(contexto.usuario.id, tarefa_id, peso)
        if isinstance(resultado, Err):
            return Ok([EnviarTexto(_INDISPONIVEL), LimparEstado()])
        variaveis = {"tarefa": str(estado.dados[f"t{indice}_d"]), "peso_label": _ROTULOS[peso]}
        return Ok([EnviarTexto(_CONFIRMADO, variaveis), LimparEstado()])


def _texto(entrada: Entrada) -> str:
    if isinstance(entrada, MensagemRecebida | RespostaOpcao):
        return entrada.texto.strip().lower()
    return ""


def _saida(texto: str, estado: EstadoConversa, contexto: Contexto) -> list[Acao] | None:
    """Encerramento por cancelamento ou por prazo vencido; ``None`` se o passo segue."""
    expira_em = estado.dados.get("expira_em")
    vencido = not isinstance(expira_em, str) or contexto.agora >= datetime.fromisoformat(expira_em)
    if texto == _CANCELAR or vencido:
        return [EnviarTexto(_CANCELADO), LimparEstado()]
    return None


def _total(dados: DadosEstado) -> int:
    total = dados.get("n")
    return total if isinstance(total, int) else 0


def _empacotar(pendentes: list[TarefaPendente], expira_em: datetime) -> DadosEstado:
    dados: dict[str, str | int | bool | None] = {
        ESPERA_NUMERO: True,
        "expira_em": expira_em.isoformat(),
        "n": len(pendentes),
    }
    for i, tarefa in enumerate(pendentes):
        dados[f"t{i}_id"] = str(tarefa.id)
        dados[f"t{i}_d"] = tarefa.descricao[:_DESCRICAO_MAXIMA]
        dados[f"t{i}_p"] = tarefa.peso
    return dados
