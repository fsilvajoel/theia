from fastapi import APIRouter, Header

router = APIRouter()


@router.post("/webhook/evolution")
async def webhook_evolution(x_api_key: str | None = Header(None)) -> dict[str, bool]:
    return {"recebido": True}
