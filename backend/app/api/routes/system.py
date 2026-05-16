from fastapi import APIRouter

from app.core.config import get_settings
from app.schemas.system import HealthResponse, WorkspaceSummary


router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        project_name=settings.project_name,
        version=settings.version,
    )


@router.get("/workspace", response_model=WorkspaceSummary)
def workspace_summary() -> WorkspaceSummary:
    settings = get_settings()
    return WorkspaceSummary(
        project_root=str(settings.project_root),
        images_dir=str(settings.images_dir),
        labels_dir=str(settings.labels_dir),
        artifacts_dir=str(settings.artifacts_dir),
        odm_projects_dir=str(settings.odm_projects_dir),
        frontend_dir=str(settings.frontend_dir),
    )

