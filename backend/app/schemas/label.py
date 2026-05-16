from pydantic import BaseModel, Field


class PolygonShape(BaseModel):
    label: str
    shape_type: str
    points: list[list[float]]
    bbox: list[float]
    area_px: float
    mask_pixel_count: int


class LabelAnnotation(BaseModel):
    image_name: str
    image_path: str
    json_path: str
    image_width: int
    image_height: int
    matched_image_exists: bool
    shape_count: int
    total_area_px: float
    total_mask_pixel_count: int
    shapes: list[PolygonShape] = Field(default_factory=list)


class LabelAnnotationBrief(BaseModel):
    image_name: str
    image_path: str
    json_path: str
    matched_image_exists: bool
    shape_count: int
    total_area_px: float
    total_mask_pixel_count: int


class LabelSummaryResponse(BaseModel):
    label_count: int
    image_count: int
    matched_pairs: int
    unmatched_json_files: list[str] = Field(default_factory=list)
    annotations: list[LabelAnnotationBrief] = Field(default_factory=list)
