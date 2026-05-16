from __future__ import annotations

import math

import numpy as np


class ProjectionService:
    """Project 3D points into OpenSfM image coordinates."""

    def rotation_matrix_from_vector(self, rotation: list[float]) -> np.ndarray:
        rotation_vector = np.asarray(rotation, dtype=np.float64)
        theta = np.linalg.norm(rotation_vector)
        if theta < 1e-12:
            return np.eye(3, dtype=np.float64)

        axis = rotation_vector / theta
        skew = np.array(
            [
                [0.0, -axis[2], axis[1]],
                [axis[2], 0.0, -axis[0]],
                [-axis[1], axis[0], 0.0],
            ],
            dtype=np.float64,
        )
        return (
            np.eye(3, dtype=np.float64)
            + math.sin(theta) * skew
            + (1.0 - math.cos(theta)) * (skew @ skew)
        )

    def project_points(
        self,
        points: np.ndarray,
        shot: dict,
        camera: dict,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        rotation_matrix = self.rotation_matrix_from_vector(shot["rotation"])
        translation = np.asarray(shot["translation"], dtype=np.float64)
        camera_points = points @ rotation_matrix.T + translation
        z_values = camera_points[:, 2]
        valid_depth = z_values > 1e-6
        if not np.any(valid_depth):
            empty = np.empty((0,), dtype=np.int32)
            return empty, empty.astype(np.float64), empty.astype(np.float64)

        x_normalized = camera_points[valid_depth, 0] / z_values[valid_depth]
        y_normalized = camera_points[valid_depth, 1] / z_values[valid_depth]
        radius_squared = x_normalized**2 + y_normalized**2

        radial = (
            1.0
            + camera.get("k1", 0.0) * radius_squared
            + camera.get("k2", 0.0) * radius_squared**2
            + camera.get("k3", 0.0) * radius_squared**3
        )
        x_distorted = (
            x_normalized * radial
            + 2.0 * camera.get("p1", 0.0) * x_normalized * y_normalized
            + camera.get("p2", 0.0) * (radius_squared + 2.0 * x_normalized**2)
        )
        y_distorted = (
            y_normalized * radial
            + camera.get("p1", 0.0) * (radius_squared + 2.0 * y_normalized**2)
            + 2.0 * camera.get("p2", 0.0) * x_normalized * y_normalized
        )

        # OpenSfM uses the image width as the scale for normalized camera coordinates.
        u_coords = (
            (camera["focal_x"] * x_distorted + camera.get("c_x", 0.0)) * camera["width"]
            + camera["width"] / 2.0
        )
        v_coords = (
            (camera["focal_y"] * y_distorted + camera.get("c_y", 0.0)) * camera["width"]
            + camera["height"] / 2.0
        )
        visible_mask = (
            (u_coords >= 0.0)
            & (u_coords < camera["width"])
            & (v_coords >= 0.0)
            & (v_coords < camera["height"])
        )
        visible_indices = np.where(valid_depth)[0][visible_mask]
        return visible_indices, u_coords[visible_mask], v_coords[visible_mask]
