from fastapi import APIRouter
from app.evaluators.base import list_evaluators
from app.providers.base import list_providers

router = APIRouter(prefix="/providers", tags=["providers"])


@router.get("")
async def get_providers() -> dict:
    return {
        "providers": list_providers(),
        "evaluators": list_evaluators(),
    }
