from __future__ import annotations

import numpy as np
import open3d as o3d

from app.schemas.analysis import GroundPlaneResponse


class GroundService:
    """Estimate ground plane with Open3D RANSAC."""

    def fit_plane(
        self,
        points: np.ndarray,
        distance_threshold: float = 0.3,
    ) -> GroundPlaneResponse:
        point_cloud = o3d.geometry.PointCloud()
        point_cloud.points = o3d.utility.Vector3dVector(points.astype(np.float64))
        plane_model, inliers = point_cloud.segment_plane(
            distance_threshold=distance_threshold,
            ransac_n=3,
            num_iterations=1000,
        )
        coefficients = np.asarray(plane_model, dtype=np.float64)
        normal_norm = np.linalg.norm(coefficients[:3])
        if normal_norm > 0:
            coefficients = coefficients / normal_norm
        return GroundPlaneResponse(
            coefficients=coefficients.astype(float).tolist(),
            inlier_count=len(inliers),
            distance_threshold=distance_threshold,
        )
