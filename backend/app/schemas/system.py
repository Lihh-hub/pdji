from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    project_name: str
    version: str


class WorkspaceSummary(BaseModel):
    project_root: str
    images_dir: str
    labels_dir: str
    artifacts_dir: str
    odm_projects_dir: str
    frontend_dir: str

