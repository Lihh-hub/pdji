from __future__ import annotations

import numpy as np
import open3d as o3d

from app.schemas.analysis import Bounds3D, SegmentationRequest, SegmentationResponse
from app.services.ground_service import GroundService
from app.services.label_service import LabelService
from app.services.project_service import ProjectService
from app.services.projection_service import ProjectionService
from app.services.volume_service import VolumeService


class SegmentationService:
    """Provide manual-label and automatic stockpile segmentation modes."""

    def __init__(self) -> None:
        self.project_service = ProjectService()
        self.label_service = LabelService()
        self.projection_service = ProjectionService()
        self.ground_service = GroundService()
        self.volume_service = VolumeService()

    def run(self, request: SegmentationRequest) -> SegmentationResponse:
        _, source_points, source_colors = self.project_service.load_point_cloud(request.project_name)
        working_points, working_colors = self.project_service.downsample_arrays(
            source_points,
            source_colors,
            max_points=request.point_budget,
        )
        ground_plane = self.ground_service.fit_plane(working_points)

        if request.mode == "manual":
            mask = self._manual_label_mask(
                project_name=request.project_name,
                points=working_points,
                min_votes=request.manual_min_votes,
                vote_ratio=request.manual_vote_ratio,
            )
            mode_message = "Manual mode uses your existing LabelMe annotations for multi-view voting."
        elif request.mode == "automatic":
            mask = self._automatic_mask(
                points=working_points,
                height_threshold=request.auto_height_threshold,
                ground_plane=ground_plane.coefficients,
            )
            mode_message = "Automatic mode uses ground removal plus point-cloud clustering."
        else:
            raise ValueError(f"Unsupported segmentation mode: {request.mode}")

        segmented_points = working_points[mask]
        segmented_colors = working_colors[mask]
        if len(segmented_points) == 0:
            raise ValueError("Segmentation produced no points. Try lowering thresholds or checking the project data.")

        preview_points, preview_colors = self.project_service.downsample_arrays(
            segmented_points,
            segmented_colors,
            max_points=request.preview_max_points,
        )
        metrics = self.volume_service.calculate(
            segmented_points=segmented_points,
            ground_plane=ground_plane.coefficients,
            grid_size=request.grid_size,
        )

        return SegmentationResponse(
            project_name=request.project_name,
            mode=request.mode,
            source_point_count=int(len(source_points)),
            working_point_count=int(len(working_points)),
            segmented_point_count=int(len(segmented_points)),
            message=mode_message,
            bounds=Bounds3D(
                min_xyz=segmented_points.min(axis=0).astype(float).tolist(),
                max_xyz=segmented_points.max(axis=0).astype(float).tolist(),
            ),
            ground_plane=ground_plane,
            metrics=metrics,
            positions=preview_points.astype(float).tolist(),
            colors=preview_colors.astype(float).tolist(),
        )

    def _manual_label_mask(
        self,
        project_name: str,
        points: np.ndarray,
        min_votes: int,
        vote_ratio: float,
    ) -> np.ndarray:
        reconstruction = self.project_service.get_reconstruction(project_name)
        hit_counts = np.zeros(len(points), dtype=np.float32)
        visible_counts = np.zeros(len(points), dtype=np.float32)
        hit_weights = np.zeros(len(points), dtype=np.float32)
        visible_weights = np.zeros(len(points), dtype=np.float32)

        available_annotations = self.label_service.get_summary().annotations
        annotated_image_names = {annotation.image_name for annotation in available_annotations}

        for image_name, shot in reconstruction["shots"].items():
            if image_name not in annotated_image_names:
                continue
            camera = reconstruction["cameras"][shot["camera"]]
            mask_array = self.label_service.build_mask_array(image_name=image_name)
            visible_indices, u_coords, v_coords = self.projection_service.project_points(
                points=points,
                shot=shot,
                camera=camera,
            )
            if len(visible_indices) == 0:
                continue

            uu = u_coords.astype(np.int32)
            vv = v_coords.astype(np.int32)
            inside_mask = mask_array[vv, uu] > 0
            visible_counts[visible_indices] += 1.0

            camera_center = -self.projection_service.rotation_matrix_from_vector(shot["rotation"]).T @ np.asarray(
                shot["translation"],
                dtype=np.float64,
            )
            distances = np.linalg.norm(points[visible_indices] - camera_center, axis=1)
            weights = 1.0 / np.maximum(distances, 1.0)
            visible_weights[visible_indices] += weights.astype(np.float32)
            hit_counts[visible_indices] += inside_mask.astype(np.float32)
            hit_weights[visible_indices] += (inside_mask.astype(np.float32) * weights).astype(np.float32)

        weighted_ratio = np.divide(
            hit_weights,
            np.maximum(visible_weights, 1e-6),
            out=np.zeros_like(hit_weights),
            where=visible_weights > 0,
        )
        mask = (hit_counts >= float(min_votes)) & (weighted_ratio >= vote_ratio)
        return self._largest_cluster_mask(points, initial_mask=mask)

    def _automatic_mask(
        self,
        points: np.ndarray,
        height_threshold: float,
        ground_plane: list[float],
    ) -> np.ndarray:
        plane = np.asarray(ground_plane[:3], dtype=np.float64)
        distances = (points @ plane + float(ground_plane[3])) / max(np.linalg.norm(plane), 1e-6)
        candidate_mask = distances >= height_threshold
        return self._largest_cluster_mask(points, initial_mask=candidate_mask)

    def _largest_cluster_mask(self, points: np.ndarray, initial_mask: np.ndarray) -> np.ndarray:
        candidate_indices = np.where(initial_mask)[0]
        if len(candidate_indices) == 0:
            return initial_mask

        candidate_points = points[candidate_indices]
        point_cloud = o3d.geometry.PointCloud()
        point_cloud.points = o3d.utility.Vector3dVector(candidate_points.astype(np.float64))
        labels = np.asarray(point_cloud.cluster_dbscan(eps=1.2, min_points=20, print_progress=False))
        valid_labels = labels[labels >= 0]
        if len(valid_labels) == 0:
            return initial_mask

        label_counts = np.bincount(valid_labels)
        largest_label = int(np.argmax(label_counts))
        refined_mask = np.zeros(len(points), dtype=bool)
        refined_mask[candidate_indices[labels == largest_label]] = True
        return refined_mask
