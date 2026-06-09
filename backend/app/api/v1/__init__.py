from fastapi import APIRouter

from app.api.v1 import auth, datasets, experiments, prompts, providers

router = APIRouter()
router.include_router(auth.router)
router.include_router(datasets.router)
router.include_router(experiments.router)
router.include_router(prompts.router)
router.include_router(providers.router)
