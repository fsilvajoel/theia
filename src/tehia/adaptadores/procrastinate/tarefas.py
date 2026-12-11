from procrastinate import App


def registrar_tarefas(app: App) -> None:
    @app.task(queue="default")
    async def processar_mensagem(mensagem_id: str) -> None:
        """Tarefa de processamento de mensagem recebida."""
        ...
        """Tarefa de processamento de mensagem recebida."""
        ...
