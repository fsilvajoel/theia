from procrastinate import App
from procrastinate.retry import RetryStrategy
from tehia.apps.worker.processador import ProcessadorMensagem


def registrar_tarefas(app: App, processador: ProcessadorMensagem | None = None) -> None:
    @app.task(
        queue="default",
        retry=RetryStrategy(max_attempts=3, exponential_wait=2),
    )
    async def processar_mensagem(mensagem_id: str) -> None:
        if processador is None:
            raise RuntimeError("processador de entrada nao configurado")
        await processador.executar(mensagem_id)
