from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import open3d as o3d

from app.core.config import get_settings
from app.schemas.analysis import Bounds3D, PointCloudPreviewResponse


class ProjectService:
    """Load ODM project artifacts and point cloud previews."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._point_cloud_cache: dict[str, tuple[Path, np.ndarray, np.ndarray]] = {}

    def get_project_dir(self, project_name: str) -> Path:
        project_dir = self.settings.odm_projects_dir / project_name
        if not project_dir.exists():
            raise ValueError(f"ODM project does not exist: {project_dir}")
        return project_dir

    def get_reconstruction(self, project_name: str) -> dict:
        reconstruction_path = self.get_project_dir(project_name) / "opensfm" / "reconstruction.json"
        if not reconstruction_path.exists():
            raise ValueError(f"Reconstruction file not found: {reconstruction_path}")
        return json.loads(reconstruction_path.read_text(encoding="utf-8"))[0]

    def get_point_cloud_path(self, project_name: str) -> Path:
        project_dir = self.get_project_dir(project_name)
        preferred_paths = [
            project_dir / "odm_filterpoints" / "point_cloud.ply",
            project_dir / "opensfm" / "undistorted" / "openmvs" / "scene_dense_dense_filtered.ply",
            project_dir / "opensfm" / "undistorted" / "openmvs" / "scene_dense.ply",
            project_dir / "odm_meshing" / "odm_mesh.ply",
        ]
        for path in preferred_paths:
            if path.exists():
                return path
        raise ValueError(f"No supported point cloud found in project: {project_dir}")

    def load_point_cloud(self, project_name: str) -> tuple[Path, np.ndarray, np.ndarray]:
        point_cloud_path = self.get_point_cloud_path(project_name)
        cached = self._point_cloud_cache.get(project_name)
        if cached and cached[0] == point_cloud_path:
            return cached

        point_cloud = o3d.io.read_point_cloud(str(point_cloud_path))
        points = np.asarray(point_cloud.points, dtype=np.float32).copy()
        if points.size == 0:
            raise ValueError(f"Point cloud is empty: {point_cloud_path}")

        if point_cloud.has_colors():
            colors = np.asarray(point_cloud.colors, dtype=np.float32).copy()
        else:
            colors = np.full_like(points, 0.7, dtype=np.float32)

        cached_value = (point_cloud_path, points, colors)
        self._point_cloud_cache[project_name] = cached_value
        return cached_value

    def downsample_arrays(
        self,
        points: np.ndarray,
        colors: np.ndarray,
        max_points: int,
    ) -> tuple[np.ndarray, np.ndarray]:
        if len(points) <= max_points:
            return points, colors
        step = max(1, len(points) // max_points)
        sampled_points = points[::step][:max_points]
        sampled_colors = colors[::step][:max_points]
        return sampled_points, sampled_colors

    def get_point_cloud_preview(self, project_name: str, max_points: int) -> PointCloudPreviewResponse:
        file_path, points, colors = self.load_point_cloud(project_name)
        sampled_points, sampled_colors = self.downsample_arrays(points, colors, max_points=max_points)
        return PointCloudPreviewResponse(
            project_name=project_name,
            file_path=str(file_path),
            point_count=int(len(points)),
            sampled_count=int(len(sampled_points)),
            bounds=Bounds3D(
                min_xyz=points.min(axis=0).astype(float).tolist(),
                max_xyz=points.max(axis=0).astype(float).tolist(),
            ),
            positions=sampled_points.astype(float).tolist(),
            colors=sampled_colors.astype(float).tolist(),
        )

