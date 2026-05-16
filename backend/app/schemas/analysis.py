from pydantic import BaseModel, Field


class Bounds3D(BaseModel):
    min_xyz: list[float]
    max_xyz: list[float]


class PointCloudPreviewResponse(BaseModel):
    project_name: str
    file_path: str
    point_count: int
    sampled_count: int
    bounds: Bounds3D
    positions: list[list[float]] = Field(default_factory=list)
    colors: list[list[float]] = Field(default_factory=list)


class SegmentationRequest(BaseModel):
    project_name: str
    mode: str = Field(default="manual")
    point_budget: int = Field(default=120000, ge=5000, le=300000)
    preview_max_points: int = Field(default=15000, ge=1000, le=50000)
    grid_size: float | None = Field(default=None)
    manual_min_votes: int = Field(default=10, ge=1, le=34)
    manual_vote_ratio: float = Field(default=0.6, ge=0.05, le=1.0)
    auto_height_threshold: float = Field(default=1.0, ge=0.1, le=10.0)


class GroundPlaneResponse(BaseModel):
    coefficients: list[float]
    inlier_count: int
    distance_threshold: float


class VolumeMetricsResponse(BaseModel):
    grid_size: float
    estimated_gsd: float
    area_m2: float
    fill_volume_m3: float
    cut_volume_m3: float
    net_volume_m3: float
    occupied_cell_count: int


class SegmentationResponse(BaseModel):
    project_name: str
    mode: str
    source_point_count: int
    working_point_count: int
    segmented_point_count: int
    message: str
    bounds: Bounds3D
    ground_plane: GroundPlaneResponse
    metrics: VolumeMetricsResponse
    positions: list[list[float]] = Field(default_factory=list)
    colors: list[list[float]] = Field(default_factory=list)

