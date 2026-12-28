"""``GET /api/recursos``: o que a tela "O que dá para fazer" mostra."""

from typing import Final

from fastapi import APIRouter

from .features import ProductFeatures
from .seguranca import Context, Registered

router: Final = APIRouter(prefix="/api")


@router.get("/recursos")
async def features(session: Registered, context: Context) -> ProductFeatures:
    admin = False
    if context.admin_emails:
        async with context.deps.scope() as work:
            admin = await work.access.email_of(session.user_id) in context.admin_emails
    return context.features.model_copy(update={"admin": admin})
