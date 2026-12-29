from datetime import datetime
from typing import cast
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from tehia.modulos.usuarios.usuario.dominio import Usuario
from tehia.modulos.usuarios.usuario.infra.modelo import UsuarioModelo
from tehia.modulos.usuarios.usuario.providers.repositorio import RepositorioUsuarios
from tehia.shared.conversa.contexto import StatusUsuario
from tehia.shared.ids import UsuarioId


class RepositorioUsuariosSQL(RepositorioUsuarios):
    """Repositório de usuários sobre uma ``AsyncSession`` do Postgres.

    Cada escrita faz commit ao final. ``criar`` usa
    ``INSERT ... ON CONFLICT (canal, telefone) DO NOTHING`` seguido de
    ``SELECT``, para duas chamadas concorrentes com a mesma chave
    devolverem o mesmo usuário.
    """

    def __init__(self, sessao: AsyncSession) -> None:
        self._sessao = sessao

    async def buscar_por_chave(self, canal: str, telefone: str) -> Usuario | None:
        resultado = await self._sessao.execute(
            select(UsuarioModelo).where(
                UsuarioModelo.canal == canal,
                UsuarioModelo.telefone == telefone,
            )
        )
        modelo = resultado.scalar_one_or_none()
        if modelo is None:
            return None
        return self._para_usuario(modelo)

    async def criar(self, canal: str, telefone: str, agora: datetime) -> Usuario:
        instrucao = (
            insert(UsuarioModelo)
            .values(
                id=UsuarioId(uuid4()),
                canal=canal,
                telefone=telefone,
                nome=None,
                fuso="America/Sao_Paulo",
                horario_checkin=None,
                status="novo",
                consentiu_em=None,
                criado_em=agora,
            )
            .on_conflict_do_nothing(index_elements=[UsuarioModelo.canal, UsuarioModelo.telefone])
        )
        await self._sessao.execute(instrucao)
        await self._sessao.commit()
        usuario = await self.buscar_por_chave(canal, telefone)
        if usuario is None:
            raise RuntimeError("usuário não encontrado após a inserção.")
        return usuario

    async def buscar_por_id(self, usuario_id: UsuarioId) -> Usuario | None:
        resultado = await self._sessao.execute(
            select(UsuarioModelo).where(UsuarioModelo.id == usuario_id)
        )
        modelo = resultado.scalar_one_or_none()
        if modelo is None:
            return None
        return self._para_usuario(modelo)

    @staticmethod
    def _para_usuario(modelo: UsuarioModelo) -> Usuario:
        return Usuario(
            id=UsuarioId(modelo.id),
            canal=modelo.canal,
            telefone=modelo.telefone,
            nome=modelo.nome,
            fuso=modelo.fuso,
            horario_checkin=modelo.horario_checkin,
            status=cast(StatusUsuario, modelo.status),
            consentiu_em=modelo.consentiu_em,
            criado_em=modelo.criado_em,
            termo_versao=modelo.termo_versao,
        )
