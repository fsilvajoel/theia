"""Gerar o código, recebê-lo pelo WhatsApp, confirmar na web e desligar. Sem commit."""

from datetime import datetime

from tehia.modulos.contas.dominio.whatsapp_link import ConfirmStatus, IssueResult, LinkView
from tehia.modulos.contas.providers.whatsapp_link import WhatsappLinkRepository
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.account_merge import AccountMergePort
from tehia.shared.portas.whatsapp_link import ClaimStatus, PhoneSideLinking


class WhatsappLinking(PhoneSideLinking):
    """O resumo do código é ``digest(secret, "ligar:" + código)``."""

    def __init__(
        self, repository: WhatsappLinkRepository, merger: AccountMergePort, secret: str
    ) -> None:
        self._repository = repository
        self._merger = merger
        self._secret = secret

    async def status(self, user_id: UsuarioId, now: datetime) -> LinkView:
        """O que a tela de Conta mostra."""
        raise NotImplementedError

    async def issue(self, user_id: UsuarioId, now: datetime) -> IssueResult:
        """Código novo, no lugar do anterior; com ao menos uma letra e um dígito."""
        raise NotImplementedError

    async def claim(self, phone_user_id: UsuarioId, typed_code: str, now: datetime) -> ClaimStatus:
        """Ver ``PhoneSideLinking``. Cada código inválido conta como erro do remetente."""
        raise NotImplementedError

    async def answer(self, phone_user_id: UsuarioId, accept: bool, now: datetime) -> bool:
        """Ver ``PhoneSideLinking``."""
        raise NotImplementedError

    async def confirm(self, user_id: UsuarioId, now: datetime) -> ConfirmStatus:
        """Só em ``WAITING_WEB``. Trava as contas, depois o código, revalida e junta.

        Número com cadastro: ele sobrevive. Sem cadastro: sobrevive a conta da web.
        """
        raise NotImplementedError

    async def cancel(self, user_id: UsuarioId) -> None:
        """Descarta o código pendente."""
        raise NotImplementedError

    async def unlink(self, user_id: UsuarioId) -> bool:
        """Desliga o WhatsApp e descarta o código pendente; ``False`` sem telefone ligado."""
        raise NotImplementedError
