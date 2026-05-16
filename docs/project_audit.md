# Project Audit

Date: 2026-04-27

## Current Health

- Backend routes are registered for system health, ODM task status, project listing, LabelMe parsing, point-cloud preview, and segmentation/volume calculation.
- Frontend now calls the ODM project list, ODM status, point-cloud preview, and segmentation APIs instead of showing only placeholder geometry.
- ODM status reconciliation has been adjusted so stale `running` states from older FastAPI processes are corrected by checking managed processes, active Docker commands, and disk outputs.
- Current `stockpile_demo` status resolves to `failed`: the log shows the ODM process received a TERM/INT signal and did not leave dense point-cloud outputs.
- Current `stockpile_demo1` status resolves to `partial`: OpenSfM reconstruction artifacts exist, but no supported dense point cloud is available yet.
- LabelMe parsing is healthy: 34 images, 34 JSON annotations, and 34 matched pairs.

## DJI Terra Volume Comparison

DJI Terra's official measurement description treats volume as a polygonal measurement area projected along elevation, compared against a specified base plane. It reports cut and fill volumes, and supports at least two base-plane strategies: lowest-point plane and mean fitted plane.

This project already aligns with the same broad idea:

- A target region is selected by manual labels or automatic point-cloud segmentation.
- A ground/base plane is fitted with RANSAC.
- A regular XY grid estimates surface height, ground height, fill, cut, net volume, and projected area.

The largest differences from DJI Terra are still:

- DJI Terra measures against a user-defined polygon and base plane directly in the 3D model workflow; this project currently uses 2D-label voting or automatic point-cloud clustering.
- DJI Terra recommends model-based volume as the more reliable reference when point-cloud density is insufficient; this project currently computes from sampled point clouds.
- DJI Terra exposes both projection area and fitted area; this project currently reports projected grid area only.
- DJI Terra supports explicit base-plane choices such as mean plane and lowest point; this project has RANSAC plane fitting and grid integration, but the UI does not yet expose all base-plane modes.
- DJI Terra keeps measurement annotations and can export records; this project does not yet persist per-measurement history or export XLSX/CSV reports.

## Recommended Next Improvements

1. Reconstruction stability:
   - Avoid rerunning ODM into a project folder that already has useful outputs unless the user selects rerun.
   - Add a stop/retry endpoint and show the last 50 log lines in the frontend.
   - Add an ODM preset for "point cloud first": `--skip-orthophoto --skip-report --pc-las`, so reporting-stage errors do not block point-cloud use.

2. Measurement parity:
   - Add base-plane selection in the UI: lowest point, mean fitted plane, RANSAC ground, and fixed elevation.
   - Add projection area and fitted area separately.
   - Persist each measurement with name, mode, base-plane method, grid size, cut/fill/net, and timestamp.

3. Algorithm accuracy:
   - Replace simple 95th percentile cell height with DSM/TIN surface interpolation when available.
   - Use alpha-shape or polygon-boundary area instead of occupied grid cells only.
   - Add uncertainty indicators based on point density, mask vote count, reprojection coverage, and grid resolution.

4. 2D-to-3D segmentation:
   - Keep current manual LabelMe voting path, but add per-point diagnostics: visible views, hit views, weighted vote ratio.
   - Add occlusion/depth consistency checks so a point behind the visible surface is not mislabeled.
   - Later replace LabelMe with SAM/YOLO masks while keeping the same mask-provider interface.

## Sources

- DJI Terra product page: https://enterprise.dji.com/dji-terra
- DJI Terra downloads and current manual entry: https://enterprise.dji.com/dji-terra/downloads
- DJI Terra annotation and measurement FAQ: https://repair.dji.com/help/content?customId=01700009291&lang=en&paperDocType=ARTICLE&re=US&spaceId=17
- DJI stockpile measurement article: https://enterprise-insights.dji.com/blog/stockpile-measurement-with-dji-drones

