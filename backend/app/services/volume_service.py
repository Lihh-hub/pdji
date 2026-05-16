from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree

from app.schemas.analysis import VolumeMetricsResponse


class VolumeService:
    """Compute stockpile area and cut/fill metrics on a regular XY grid."""

    def estimate_spacing(self, points: np.ndarray, sample_limit: int = 3000) -> float:
        if len(points) < 2:
            return 0.5
        sample = points if len(points) <= sample_limit else points[:: max(1, len(points) // sample_limit)]
        xy = sample[:, :2]
        tree = cKDTree(xy)
        distances, _ = tree.query(xy, k=2)
        nn_distances = distances[:, 1]
        median_distance = float(np.median(nn_distances))
        return max(median_distance, 0.05)

    def calculate(
        self,
        segmented_points: np.ndarray,
        ground_plane: list[float],
        grid_size: float | None = None,
    ) -> VolumeMetricsResponse:
        if len(segmented_points) == 0:
            return VolumeMetricsResponse(
                grid_size=grid_size or 0.5,
                estimated_gsd=0.0,
                area_m2=0.0,
                fill_volume_m3=0.0,
                cut_volume_m3=0.0,
                net_volume_m3=0.0,
                occupied_cell_count=0,
            )

        estimated_spacing = self.estimate_spacing(segmented_points)
        effective_grid_size = float(grid_size or max(estimated_spacing * 1.5, 0.1))

        min_xy = segmented_points[:, :2].min(axis=0)
        indices = np.floor((segmented_points[:, :2] - min_xy) / effective_grid_size).astype(np.int32)

        grouped: dict[tuple[int, int], list[float]] = {}
        for index_pair, z_value in zip(indices, segmented_points[:, 2], strict=False):
            grouped.setdefault((int(index_pair[0]), int(index_pair[1])), []).append(float(z_value))

        a, b, c, d = [float(value) for value in ground_plane]
        if abs(c) < 1e-6:
            c = 1.0

        grid_area = effective_grid_size * effective_grid_size
        fill_volume = 0.0
        cut_volume = 0.0
        occupied_cell_count = 0
        for (grid_x, grid_y), z_values in grouped.items():
            cell_center_x = min_xy[0] + (grid_x + 0.5) * effective_grid_size
            cell_center_y = min_xy[1] + (grid_y + 0.5) * effective_grid_size
            ground_z = -(a * cell_center_x + b * cell_center_y + d) / c
            surface_z = float(np.percentile(np.asarray(z_values), 95))
            delta_h = surface_z - ground_z
            occupied_cell_count += 1
            if delta_h >= 0:
                fill_volume += delta_h * grid_area
            else:
                cut_volume += abs(delta_h) * grid_area

        area_m2 = occupied_cell_count * grid_area
        net_volume = fill_volume - cut_volume
        return VolumeMetricsResponse(
            grid_size=effective_grid_size,
            estimated_gsd=estimated_spacing,
            area_m2=area_m2,
            fill_volume_m3=fill_volume,
            cut_volume_m3=cut_volume,
            net_volume_m3=net_volume,
            occupied_cell_count=occupied_cell_count,
        )
