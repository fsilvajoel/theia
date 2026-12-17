"""Resposta "Fiz": cancela o pendente e passa pelo ponto de integração TD-01."""

from datetime import timedelta

from tests.fakes.cenario_lembrete import CenarioLembrete

from tehia.modulos.captura.tarefa.dominio.tarefa import StatusTarefa
from tehia.modulos.lembretes.fluxos.lembrete import FluxoLembrete
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import RespostaOpcao
from tehia.shared.portas.lembretes import CompletionProgress, PedidoConclusao


async def test_fiz_nao_deixa_job_e_retry_nao_duplica() -> None:
    cenario = CenarioLembrete()
    tarefa = await cenario.criar_tarefa("pagar boleto")
    await cenario.disparar(tarefa, cenario.relogio.agora())
    assert cenario.chaves_pendentes() == {f"lembrete.{tarefa}.2"}

    await cenario.responder("1", id_mensagem="fiz")
    canceladas = list(cenario.fila.canceladas)
    await cenario.responder("1", id_mensagem="fiz")

    assert cenario.chaves_pendentes() == set()
    assert cenario.fila.canceladas == canceladas
    assert cenario.tarefas.tarefas[0].status is StatusTarefa.FEITA
    assert cenario.tipos_de_evento().count("lembrete.respondido") == 1


class _Conclusao:
    def __init__(self) -> None:
        self.pedidos: list[PedidoConclusao] = []

    async def concluir(self, pedido: PedidoConclusao) -> CompletionProgress | None:
        self.pedidos.append(pedido)
        return None


async def test_fiz_aciona_o_ponto_de_integracao() -> None:
    cenario = CenarioLembrete()
    tarefa = await cenario.criar_tarefa("pagar boleto")
    await cenario.disparar(tarefa, cenario.relogio.agora())
    usuario = UsuarioId(cenario.tarefas.tarefas[0].usuario_id)
    conclusao = _Conclusao()
    agora = cenario.relogio.agora() + timedelta(minutes=1)
    contexto = Contexto(
        usuario=UsuarioContexto(id=usuario, status="ativo", fuso="America/Manaus", destino="x"),
        agora=agora,
        id_entrada="msg-9",
        flags={},
    )

    fluxo = FluxoLembrete(cenario.tarefas, cenario.config, conclusao)
    await fluxo.iniciar(RespostaOpcao(opcao_id="1", texto="Fiz"), contexto)

    assert conclusao.pedidos == [PedidoConclusao(usuario, tarefa, "America/Manaus", "msg-9", agora)]
