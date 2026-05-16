from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from shapely.geometry import Polygon

from app.core.config import get_settings
from app.schemas.label import (
    LabelAnnotation,
    LabelAnnotationBrief,
    LabelSummaryResponse,
    PolygonShape,
)


class LabelService:
    """Parse LabelMe polygon annotations into a unified in-memory structure."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._annotations: dict[str, LabelAnnotation] = {}
        self._mask_cache: dict[str, np.ndarray] = {}

    def get_summary(self, force_refresh: bool = False) -> LabelSummaryResponse:
        annotations = self._load_annotations(force_refresh=force_refresh)
        annotation_list = list(annotations.values())
        return LabelSummaryResponse(
            label_count=len(annotation_list),
            image_count=len(list(self.settings.images_dir.glob("*.*"))),
            matched_pairs=sum(1 for item in annotation_list if item.matched_image_exists),
            unmatched_json_files=[
                item.json_path for item in annotation_list if not item.matched_image_exists
            ],
            annotations=[
                LabelAnnotationBrief(
                    image_name=item.image_name,
                    image_path=item.image_path,
                    json_path=item.json_path,
                    matched_image_exists=item.matched_image_exists,
                    shape_count=item.shape_count,
                    total_area_px=item.total_area_px,
                    total_mask_pixel_count=item.total_mask_pixel_count,
                )
                for item in annotation_list
            ],
        )

    def get_annotation(self, image_name: str, force_refresh: bool = False) -> LabelAnnotation:
        annotations = self._load_annotations(force_refresh=force_refresh)
        normalized_name = image_name.lower()
        if normalized_name in annotations:
            return annotations[normalized_name]

        for item in annotations.values():
            if Path(item.image_name).stem.lower() == normalized_name:
                return item
        raise ValueError(f"Label annotation not found for image '{image_name}'.")

    def build_mask_array(self, image_name: str, force_refresh: bool = False) -> np.ndarray:
        cache_key = image_name.lower()
        if cache_key in self._mask_cache and not force_refresh:
            return self._mask_cache[cache_key]
        annotation = self.get_annotation(image_name=image_name, force_refresh=force_refresh)
        mask = np.zeros((annotation.image_height, annotation.image_width), dtype=np.uint8)
        for shape in annotation.shapes:
            polygon_mask = self._rasterize_polygon(
                points=shape.points,
                width=annotation.image_width,
                height=annotation.image_height,
            )
            mask = np.maximum(mask, polygon_mask)
        self._mask_cache[cache_key] = mask
        return mask

    def _load_annotations(self, force_refresh: bool = False) -> dict[str, LabelAnnotation]:
        if self._annotations and not force_refresh:
            return self._annotations

        annotations: dict[str, LabelAnnotation] = {}
        self._mask_cache = {}
        for json_path in sorted(self.settings.labels_dir.glob("*.json")):
            annotation = self._parse_labelme_json(json_path)
            annotations[annotation.image_name.lower()] = annotation
        self._annotations = annotations
        return annotations

    def _parse_labelme_json(self, json_path: Path) -> LabelAnnotation:
        payload = json.loads(json_path.read_text(encoding="utf-8"))
        image_name = payload.get("imagePath") or f"{json_path.stem}.JPG"
        image_path = self.settings.images_dir / image_name
        image_width = int(payload.get("imageWidth", 0))
        image_height = int(payload.get("imageHeight", 0))

        parsed_shapes: list[PolygonShape] = []
        total_area = 0.0
        total_mask_pixels = 0
        for shape in payload.get("shapes", []):
            if shape.get("shape_type") != "polygon":
                continue
            points = [[float(x), float(y)] for x, y in shape.get("points", [])]
            if len(points) < 3:
                continue
            polygon = Polygon(points)
            area_px = float(polygon.area)
            xs = [point[0] for point in points]
            ys = [point[1] for point in points]
            bbox = [min(xs), min(ys), max(xs), max(ys)]
            mask_array = self._rasterize_polygon(points=points, width=image_width, height=image_height)
            mask_pixel_count = int(mask_array.sum())
            total_area += area_px
            total_mask_pixels += mask_pixel_count
            parsed_shapes.append(
                PolygonShape(
                    label=str(shape.get("label", "")),
                    shape_type=str(shape.get("shape_type", "polygon")),
                    points=points,
                    bbox=bbox,
                    area_px=area_px,
                    mask_pixel_count=mask_pixel_count,
                )
            )

        return LabelAnnotation(
            image_name=image_name,
            image_path=str(image_path),
            json_path=str(json_path),
            image_width=image_width,
            image_height=image_height,
            matched_image_exists=image_path.exists(),
            shape_count=len(parsed_shapes),
            total_area_px=total_area,
            total_mask_pixel_count=total_mask_pixels,
            shapes=parsed_shapes,
        )

    def _rasterize_polygon(self, points: list[list[float]], width: int, height: int) -> np.ndarray:
        mask = Image.new("L", (width, height), 0)
        draw = ImageDraw.Draw(mask)
        draw.polygon([(point[0], point[1]) for point in points], outline=1, fill=1)
        return np.asarray(mask, dtype=np.uint8)
