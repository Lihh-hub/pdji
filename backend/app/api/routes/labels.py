from fastapi import APIRouter, HTTPException, Query

from app.schemas.label import LabelAnnotation, LabelSummaryResponse
from app.services.label_service import LabelService


router = APIRouter()
label_service = LabelService()


@router.get("/summary", response_model=LabelSummaryResponse)
def get_label_summary(refresh: bool = Query(default=False)) -> LabelSummaryResponse:
    return label_service.get_summary(force_refresh=refresh)


@router.get("/annotation", response_model=LabelAnnotation)
def get_label_annotation(
    image_name: str = Query(..., description="Image filename or stem"),
    refresh: bool = Query(default=False),
) -> LabelAnnotation:
    try:
        return label_service.get_annotation(image_name=image_name, force_refresh=refresh)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
