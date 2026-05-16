from fastapi import APIRouter, HTTPException, Query

from app.schemas.odm import OdmLoadRequest, OdmProjectSummary, OdmRunRequest, OdmStatusResponse
from app.services.odm_service import OdmService


router = APIRouter()
odm_service = OdmService()


@router.get("/status", response_model=OdmStatusResponse)
def get_odm_status(project_name: str | None = Query(default=None)) -> OdmStatusResponse:
    try:
        return odm_service.get_status(project_name=project_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/projects", response_model=list[OdmProjectSummary])
def list_odm_projects() -> list[OdmProjectSummary]:
    return odm_service.list_projects()


@router.post("/run", response_model=OdmStatusResponse)
def run_odm(request: OdmRunRequest) -> OdmStatusResponse:
    try:
        return odm_service.prepare_run(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/load", response_model=OdmStatusResponse)
def load_odm_result(request: OdmLoadRequest) -> OdmStatusResponse:
    try:
        return odm_service.load_existing_result(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
