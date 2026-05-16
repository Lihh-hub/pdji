from pydantic import BaseModel, Field


class OdmRunRequest(BaseModel):
    project_name: str = Field(default="default_project")
    image_dir: str | None = Field(default=None)
    quality: str = Field(default="medium")
    use_existing_result: bool = Field(default=False)
    extra_options: list[str] = Field(
        default_factory=lambda: ["--dsm", "--pc-las", "--pc-ept", "--skip-report"],
    )


class OdmLoadRequest(BaseModel):
    project_name: str
    project_dir: str | None = Field(default=None)


class OdmOutputFiles(BaseModel):
    point_clouds: list[str] = Field(default_factory=list)
    meshes: list[str] = Field(default_factory=list)
    orthophotos: list[str] = Field(default_factory=list)
    models: list[str] = Field(default_factory=list)
    reconstructions: list[str] = Field(default_factory=list)
    reports: list[str] = Field(default_factory=list)


class OdmProjectSummary(BaseModel):
    project_name: str
    project_dir: str
    status: str
    message: str
    updated_at: str | None = None
    point_cloud_count: int = 0
    has_reconstruction: bool = False
    has_orthophoto: bool = False


class OdmStatusResponse(BaseModel):
    status: str
    message: str
    project_name: str
    image_dir: str
    project_dir: str
    expected_output_dir: str
    docker_command: list[str]
    log_path: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    pid: int | None = None
    return_code: int | None = None
    image_count: int = 0
    outputs: OdmOutputFiles = Field(default_factory=OdmOutputFiles)
