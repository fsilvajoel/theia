from collections.abc import Mapping, Sequence
from dataclasses import dataclass

from tehia.modulos.conversa.estado.providers.repositorio import RepositorioEstado
from tehia.modulos.conversa.textos.carregador import Textos
from tehia.shared.conversa.acoes import (
    Acao,
    Agendar,
    AlertarOperador,
    Cancelar,
    EnviarTexto,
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
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.eventos import EventoDominio, EventosPort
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
            elif isinstance(acao, EnviarTexto | Agendar | Cancelar | AlertarOperador):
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
