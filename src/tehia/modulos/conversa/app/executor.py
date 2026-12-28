from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from tehia.modulos.conversa.app.providers.registro_execucao import RegistroExecucao
from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    AlertarOperador,
    Cancelar,
    ChaveTexto,
    EnviarImagem,
    EnviarTexto,
    EsquecerUsuario,
    LimparEstado,
    Pausar,
    Perguntar,
    RegistrarEvento,
    Retomar,
    SalvarEstado,
    TipoEvento,
)
from tehia.shared.conversa.contexto import Contexto
from tehia.shared.conversa.estado import validar_dados
from tehia.shared.erros import Erro
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import CanalPort
from tehia.shared.portas.eventos import EventoDominio, EventosPort
from tehia.shared.portas.fila import FilaPort, JSONValue
from tehia.shared.portas.leitura_configuracao import LeituraConfiguracaoPort
from tehia.shared.portas.pausa import PausaPort
from tehia.shared.portas.perguntas import PerguntasPort
from tehia.shared.resultado import Err


@dataclass(frozen=True, slots=True)
class ExecutorTransacional:
    """Executa a fase transacional das ações do motor, em ordem.

    A fase 1 usa só o repositório de estado e as portas de eventos,
    pausa e perguntas: nunca toca canal nem fila. As ações de efeito
    externo (``EnviarTexto``, ``Perguntar`` quando registrado,
    ``Agendar``, ``Cancelar`` e ``AlertarOperador``) são apenas
    separadas e devolvidas, na ordem original, para a fase 2.
    """

    repositorio_estado: RepositorioEstado
    eventos: EventosPort
    pausa: PausaPort
    perguntas: PerguntasPort
    textos: Textos

    async def fase1(
        self, usuario_id: UsuarioId, acoes: Sequence[Acao], contexto: Contexto
    ) -> list[Acao]:
        """Executa as ações transacionais e devolve as ações da fase 2."""
        fase2: list[Acao] = []
        # Depois do APAGAR (inclusive o ``rota.decidida`` do roteador), nada é gravado.
        if any(isinstance(acao, EsquecerUsuario) for acao in acoes):
            acoes = [
                acao
                for acao in acoes
                if not isinstance(acao, RegistrarEvento | SalvarEstado | Perguntar)
            ]
        for acao in acoes:
            if isinstance(acao, SalvarEstado):
                await self._salvar_estado(usuario_id, acao, contexto)
            elif isinstance(acao, LimparEstado):
                await self.repositorio_estado.limpar(usuario_id)
            elif isinstance(acao, RegistrarEvento):
                await self.eventos.registrar(
                    EventoDominio(
                        tipo=acao.tipo,
                        usuario_id=usuario_id,
                        ocorrido_em=contexto.agora,
                        dados=acao.dados,
                    )
                )
            elif isinstance(acao, Pausar):
                await self.pausa.pausar(usuario_id, acao.motivo, contexto.agora)
            elif isinstance(acao, Retomar):
                await self.pausa.retomar(usuario_id, contexto.agora)
            elif isinstance(acao, Perguntar):
                if await self._registrar_pergunta(usuario_id, acao, contexto):
                    fase2.append(acao)
            elif isinstance(
                acao, EnviarTexto | EnviarImagem | Agendar | Cancelar | AlertarOperador
            ):
                fase2.append(acao)
        return fase2

    async def _salvar_estado(
        self, usuario_id: UsuarioId, acao: SalvarEstado, contexto: Contexto
    ) -> None:
        resultado = validar_dados(acao.dados)
        if isinstance(resultado, Err):
            await self._registrar_recusado(
                usuario_id,
                contexto,
                {"fluxo": acao.fluxo, "codigo": resultado.erro[0].codigo},
            )
            return
        await self.repositorio_estado.salvar(
            usuario_id,
            acao.fluxo,
            acao.passo,
            resultado.valor,
            contexto.agora,
        )

    async def _registrar_pergunta(
        self, usuario_id: UsuarioId, acao: Perguntar, contexto: Contexto
    ) -> bool:
        """Renderiza as opções e registra a pergunta; False se descartar."""
        opcoes_renderizadas: list[str] = []
        for opcao in acao.opcoes:
            resultado = self.textos.renderizar(opcao, acao.variaveis)
            if isinstance(resultado, Err):
                await self._registrar_recusado(
                    usuario_id, contexto, {"codigo": resultado.erro.codigo}
                )
                return False
            opcoes_renderizadas.append(resultado.valor)
        await self.perguntas.registrar(usuario_id, acao, tuple(opcoes_renderizadas), contexto.agora)
        return True

    async def _registrar_recusado(
        self,
        usuario_id: UsuarioId,
        contexto: Contexto,
        dados: Mapping[str, str],
    ) -> None:
        await self.eventos.registrar(
            EventoDominio(
                tipo=TipoEvento("estado.recusado"),
                usuario_id=usuario_id,
                ocorrido_em=contexto.agora,
                dados=dados,
            )
        )


@dataclass(frozen=True, slots=True)
class ErroEfeito(Exception):
    """Falha de um efeito da fase 2, com o código do erro que a causou.

    Levantada para o chamador poder repetir a fase 2 inteira: a chave
    idempotente do efeito que falhou já foi desmarcada, então a nova
    tentativa executa esse efeito de novo (sem repetir os anteriores).
    """

    codigo: str
    mensagem: str = ""

    @property
    def erro(self) -> Erro:
        return Erro(codigo=self.codigo, mensagem=self.mensagem or self.codigo)


@dataclass(frozen=True, slots=True)
class ExecutorEfeitos:
    """Executa a fase 2 das ações do motor, em ordem, de forma idempotente.

    Só executa ``EnviarTexto``, ``Perguntar``, ``Agendar``, ``Cancelar``
    e ``AlertarOperador``; ações de fase 1 recebidas por engano são
    ignoradas. Antes de cada efeito, a chave ``id_entrada:indice`` é
    marcada no registro: se já estava marcada, o efeito é pulado, então
    rodar a fase 2 duas vezes com o mesmo ``id_entrada`` envia uma vez
    só. Se o efeito falhar, a chave é desmarcada e um ``ErroEfeito`` com
    o código do erro é levantado para a nova tentativa.
    """

    canal: CanalPort
    fila: FilaPort
    textos: Textos
    registro: RegistroExecucao
    config: LeituraConfiguracaoPort

    async def fase2(self, acoes: Sequence[Acao], contexto: Contexto) -> None:
        """Executa os efeitos das ações, na ordem recebida, uma vez cada."""
        for indice, acao in enumerate(acoes):
            if not isinstance(
                acao,
                EnviarTexto | EnviarImagem | Perguntar | Agendar | Cancelar | AlertarOperador,
            ):
                continue
            chave = f"{contexto.id_entrada}:{indice}"
            if not await self.registro.marcar(chave, contexto.agora):
                continue
            try:
                await self._executar(acao, contexto)
            except ErroEfeito:
                await self.registro.desmarcar(chave)
                raise
            except Exception:
                await self.registro.desmarcar(chave)
                raise

    async def _executar(
        self,
        acao: EnviarTexto | EnviarImagem | Perguntar | Agendar | Cancelar | AlertarOperador,
        contexto: Contexto,
    ) -> None:
        if isinstance(acao, EnviarTexto):
            texto = self._renderizar(acao.chave, acao.variaveis)
            envio = await self.canal.enviar_texto(contexto.usuario.destino, texto)
            if isinstance(envio, Err):
                raise ErroEfeito(codigo=envio.erro.codigo, mensagem=envio.erro.mensagem)
        elif isinstance(acao, EnviarImagem):
            legenda = self._renderizar(acao.chave, acao.variaveis)
            imagem = await self.canal.enviar_imagem(contexto.usuario.destino, acao.imagem, legenda)
            if isinstance(imagem, Err):
                raise ErroEfeito(codigo=imagem.erro.codigo, mensagem=imagem.erro.mensagem)
        elif isinstance(acao, Perguntar):
            texto = self._renderizar(acao.chave, acao.variaveis)
            opcoes = tuple(self._renderizar(opcao, acao.variaveis) for opcao in acao.opcoes)
            if acao.text_only:
                numbered = "\n".join(f"{i}. {o}" for i, o in enumerate(opcoes, start=1))
                pergunta = await self.canal.enviar_texto(
                    contexto.usuario.destino, f"{texto}\n{numbered}"
                )
            else:
                pergunta = await self.canal.perguntar(
                    contexto.usuario.destino, str(acao.pergunta_id), texto, opcoes
                )
            if isinstance(pergunta, Err):
                raise ErroEfeito(codigo=pergunta.erro.codigo, mensagem=pergunta.erro.mensagem)
        elif isinstance(acao, Agendar):
            dados: dict[str, JSONValue] = {chave: valor for chave, valor in acao.dados.items()}
            kwargs: dict[str, JSONValue] = {
                "usuario_id": str(contexto.usuario.id),
                "fluxo": acao.fluxo,
                "tipo": acao.tipo,
                "id_evento": acao.chave,
                "dados": dados,
            }
            scheduled_job = await self.fila.agendar(
                acao.chave, acao.quando, "disparar_evento_proativo", kwargs
            )
            if (
                isinstance(scheduled_job, Err)
                and scheduled_job.erro.codigo != "fila.ja_enfileirado"
            ):
                raise ErroEfeito(
                    codigo=scheduled_job.erro.codigo, mensagem=scheduled_job.erro.mensagem
                )
        elif isinstance(acao, Cancelar):
            cancelamento = await self.fila.cancelar(acao.chave)
            if isinstance(cancelamento, Err):
                raise ErroEfeito(
                    codigo=cancelamento.erro.codigo, mensagem=cancelamento.erro.mensagem
                )
        else:  # AlertarOperador: texto fixo, sem nenhum conteúdo do usuário.
            numero = self.config.get("numero_operador")
            if not numero:
                raise ErroEfeito(
                    codigo="operador.sem_numero",
                    mensagem="O número do operador não está configurado.",
                )
            texto = self._renderizar(ChaveTexto("operador.alerta_crise"), {})
            alerta = await self.canal.enviar_texto(numero, texto)
            if isinstance(alerta, Err):
                raise ErroEfeito(codigo=alerta.erro.codigo, mensagem=alerta.erro.mensagem)

    def _renderizar(self, chave: ChaveTexto, variaveis: Mapping[str, str]) -> str:
        resultado = self.textos.renderizar(chave, variaveis)
        if isinstance(resultado, Err):
            raise ErroEfeito(codigo=resultado.erro.codigo, mensagem=resultado.erro.mensagem)
        return resultado.valor
