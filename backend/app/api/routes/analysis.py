from fastapi import APIRouter, HTTPException, Query

from app.schemas.analysis import PointCloudPreviewResponse, SegmentationRequest, SegmentationResponse
from app.services.project_service import ProjectService
from app.services.segmentation_service import SegmentationService


router = APIRouter()
project_service = ProjectService()
segmentation_service = SegmentationService()


@router.get("/pointcloud/preview", response_model=PointCloudPreviewResponse)
def get_pointcloud_preview(
    project_name: str = Query(...),
    max_points: int = Query(default=15000, ge=1000, le=50000),
) -> PointCloudPreviewResponse:
    try:
        return project_service.get_point_cloud_preview(project_name=project_name, max_points=max_points)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/segmentation/run", response_model=SegmentationResponse)
def run_segmentation(request: SegmentationRequest) -> SegmentationResponse:
    try:
        return segmentation_service.run(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

