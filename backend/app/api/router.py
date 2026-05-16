from fastapi import APIRouter

from app.api.routes import analysis, labels, odm, system


api_router = APIRouter()
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(analysis.router, prefix="/analysis", tags=["analysis"])
api_router.include_router(labels.router, prefix="/labels", tags=["labels"])
api_router.include_router(odm.router, prefix="/odm", tags=["odm"])
