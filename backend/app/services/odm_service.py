from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock, Thread

from app.core.config import get_settings
from app.schemas.odm import OdmLoadRequest, OdmOutputFiles, OdmProjectSummary, OdmRunRequest, OdmStatusResponse


class OdmService:
    """Manage ODM reconstruction jobs and persisted task metadata."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._lock = Lock()
        self._tasks: dict[str, OdmStatusResponse] = {}
        self._processes: dict[str, subprocess.Popen[str]] = {}
        self._latest_project_name: str | None = None
        self._tasks_dir = self.settings.artifacts_dir / "odm_tasks"
        self._tasks_dir.mkdir(parents=True, exist_ok=True)
        self.settings.odm_projects_dir.mkdir(parents=True, exist_ok=True)
        self.settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
        self._load_saved_tasks()

    def get_status(self, project_name: str | None = None) -> OdmStatusResponse:
        normalized_name = self._resolve_project_name(project_name)
        if normalized_name is None:
            return self._build_response(
                project_name="default_project",
                image_dir=self.settings.images_dir,
                project_dir=self.settings.odm_projects_dir / "default_project",
                status="idle",
                message="ODM service is ready. Submit a run request to start reconstruction.",
            )
        if normalized_name not in self._tasks:
            raise ValueError(f"ODM task not found for project '{normalized_name}'.")
        reconciled = self._reconcile_task_state(self._tasks[normalized_name])
        self._tasks[normalized_name] = reconciled
        self._save_task(reconciled)
        return reconciled

    def prepare_run(self, request: OdmRunRequest) -> OdmStatusResponse:
        self._ensure_docker_ready()
        project_name = self._normalize_project_name(request.project_name)
        image_dir = Path(request.image_dir) if request.image_dir else self.settings.images_dir
        if not image_dir.exists():
            raise ValueError(f"Image directory does not exist: {image_dir}")

        if request.use_existing_result:
            return self.load_existing_result(OdmLoadRequest(project_name=project_name))

        project_dir = self.settings.odm_projects_dir / project_name
        project_images_dir = project_dir / "images"
        image_count = self._sync_images(image_dir=image_dir, project_images_dir=project_images_dir)
        if image_count == 0:
            raise ValueError(f"No supported images were found in: {image_dir}")

        with self._lock:
            existing_task = self._tasks.get(project_name)
            if existing_task and existing_task.status in {"queued", "running"}:
                return existing_task

            response = self._build_response(
                project_name=project_name,
                image_dir=project_images_dir,
                project_dir=project_dir,
                status="queued",
                message="ODM task queued.",
                image_count=image_count,
                outputs=self._discover_outputs(project_dir),
                started_at=self._utc_now(),
            )
            self._latest_project_name = project_name
            self._tasks[project_name] = response
            self._save_task(response)

        Thread(
            target=self._run_task,
            args=(project_name, list(request.extra_options)),
            daemon=True,
        ).start()
        return response

    def list_projects(self) -> list[OdmProjectSummary]:
        project_names = {
            path.name for path in self.settings.odm_projects_dir.iterdir() if path.is_dir()
        }
        project_names.update(self._tasks.keys())

        summaries: list[OdmProjectSummary] = []
        for project_name in sorted(project_names):
            project_dir = self.settings.odm_projects_dir / project_name
            task = self._tasks.get(project_name)
            if task:
                task = self._reconcile_task_state(task)
                self._tasks[project_name] = task
                self._save_task(task)
                outputs = task.outputs
                status = task.status
                message = task.message
                updated_at = task.completed_at or task.started_at
            else:
                outputs = self._discover_outputs(project_dir)
                status = self._status_from_outputs(outputs)
                message = self._message_from_outputs(outputs)
                updated_at = self._mtime_iso(project_dir)

            summaries.append(
                OdmProjectSummary(
                    project_name=project_name,
                    project_dir=str(project_dir),
                    status=status,
                    message=message,
                    updated_at=updated_at,
                    point_cloud_count=len(outputs.point_clouds),
                    has_reconstruction=bool(outputs.reconstructions),
                    has_orthophoto=bool(outputs.orthophotos),
                )
            )

        summaries.sort(key=lambda item: item.updated_at or "", reverse=True)
        return summaries

    def load_existing_result(self, request: OdmLoadRequest) -> OdmStatusResponse:
        project_name = self._normalize_project_name(request.project_name)
        project_dir = Path(request.project_dir) if request.project_dir else self.settings.odm_projects_dir / project_name
        if not project_dir.exists():
            raise ValueError(f"ODM project directory does not exist: {project_dir}")

        image_dir = project_dir / "images"
        outputs = self._discover_outputs(project_dir)
        status = self._status_from_outputs(outputs)
        message = self._message_from_outputs(outputs)
        response = self._build_response(
            project_name=project_name,
            image_dir=image_dir if image_dir.exists() else self.settings.images_dir,
            project_dir=project_dir,
            status=status,
            message=message,
            outputs=outputs,
            image_count=self._count_images(image_dir) if image_dir.exists() else 0,
            completed_at=self._utc_now() if status in {"completed", "partial"} else None,
        )
        with self._lock:
            self._latest_project_name = project_name
            self._tasks[project_name] = response
            self._save_task(response)
        return response

    def _run_task(self, project_name: str, extra_options: list[str]) -> None:
        with self._lock:
            state = self._tasks[project_name]
            project_dir = Path(state.project_dir)
            log_path = self._task_log_path(project_name)
            command = self._build_docker_command(project_name=project_name, extra_options=extra_options)
            running_state = state.model_copy(
                update={
                    "status": "running",
                    "message": "ODM reconstruction is running.",
                    "docker_command": command,
                    "log_path": str(log_path),
                    "started_at": self._utc_now(),
                }
            )
            self._tasks[project_name] = running_state
            self._save_task(running_state)

        process: subprocess.Popen[str] | None = None
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            with log_path.open("a", encoding="utf-8") as log_file:
                process = subprocess.Popen(
                    command,
                    cwd=self.settings.project_root,
                    stdout=log_file,
                    stderr=subprocess.STDOUT,
                    text=True,
                )
                with self._lock:
                    running_state = self._tasks[project_name].model_copy(update={"pid": process.pid})
                    self._tasks[project_name] = running_state
                    self._processes[project_name] = process
                    self._save_task(running_state)
                return_code = process.wait()
            outputs = self._discover_outputs(project_dir)
            if return_code == 0:
                final_status = "completed"
                final_message = "ODM reconstruction finished successfully."
            elif self._has_outputs(outputs):
                final_status = self._status_from_outputs(outputs, warning=True)
                final_message = self._message_from_outputs(outputs, return_code=return_code)
            else:
                final_status = "failed"
                final_message = f"ODM reconstruction failed with exit code {return_code}."
            updated_state = self._tasks[project_name].model_copy(
                update={
                    "status": final_status,
                    "message": final_message,
                    "return_code": return_code,
                    "completed_at": self._utc_now(),
                    "outputs": outputs,
                }
            )
        except Exception as exc:
            updated_state = self._tasks[project_name].model_copy(
                update={
                    "status": "failed",
                    "message": f"ODM reconstruction crashed before completion: {exc}",
                    "completed_at": self._utc_now(),
                }
            )
        finally:
            with self._lock:
                self._tasks[project_name] = updated_state
                self._processes.pop(project_name, None)
                self._save_task(updated_state)
                if process and process.poll() is None:
                    process.terminate()

    def _build_response(
        self,
        project_name: str,
        image_dir: Path,
        project_dir: Path,
        status: str,
        message: str,
        outputs: OdmOutputFiles | None = None,
        image_count: int = 0,
        log_path: str | None = None,
        started_at: str | None = None,
        completed_at: str | None = None,
        pid: int | None = None,
        return_code: int | None = None,
    ) -> OdmStatusResponse:
        return OdmStatusResponse(
            status=status,
            message=message,
            project_name=project_name,
            image_dir=str(image_dir),
            project_dir=str(project_dir),
            expected_output_dir=str(project_dir),
            docker_command=self._build_docker_command(project_name=project_name, extra_options=[]),
            log_path=log_path,
            started_at=started_at,
            completed_at=completed_at,
            pid=pid,
            return_code=return_code,
            image_count=image_count,
            outputs=outputs or OdmOutputFiles(),
        )

    def _build_docker_command(self, project_name: str, extra_options: list[str]) -> list[str]:
        dataset_mount = f"{self.settings.odm_projects_dir.resolve()}:/datasets"
        command = [
            "docker",
            "run",
            "--rm",
            "-v",
            dataset_mount,
            "opendronemap/odm",
            "--project-path",
            "/datasets",
            project_name,
        ]
        command.extend(extra_options)
        return command

    def _ensure_docker_ready(self) -> None:
        checks = [
            ["docker", "version", "--format", "{{.Server.Version}}"],
            ["docker", "image", "inspect", "opendronemap/odm:latest"],
        ]
        for command in checks:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode != 0:
                stderr = result.stderr.strip() or result.stdout.strip()
                raise ValueError(f"Docker/ODM is not ready: {' '.join(command)} -> {stderr}")

    def _sync_images(self, image_dir: Path, project_images_dir: Path) -> int:
        project_images_dir.mkdir(parents=True, exist_ok=True)
        supported_suffixes = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
        images = sorted(
            file_path
            for file_path in image_dir.iterdir()
            if file_path.is_file() and file_path.suffix.lower() in supported_suffixes
        )
        for src in images:
            dst = project_images_dir / src.name
            if not dst.exists() or dst.stat().st_size != src.stat().st_size:
                shutil.copy2(src, dst)
        return len(images)

    def _discover_outputs(self, project_dir: Path) -> OdmOutputFiles:
        if not project_dir.exists():
            return OdmOutputFiles()

        def collect(*patterns: str) -> list[str]:
            matches: list[str] = []
            for pattern in patterns:
                matches.extend(str(path) for path in sorted(project_dir.rglob(pattern)))
            return matches

        return OdmOutputFiles(
            point_clouds=collect("*.ply", "*.las", "*.laz", "*.copc.laz"),
            meshes=collect("*.obj", "*.glb", "*.gltf", "*.mtl"),
            orthophotos=collect("*.tif", "*.tiff", "*.kmz", "*.png"),
            models=collect("*.ept.json", "*.geojson", "*.gpkg"),
            reconstructions=collect("reconstruction.json", "cameras.json", "shots.geojson", "reference_lla.json"),
            reports=collect("*.pdf", "stats.json", "log.json"),
        )

    def _resolve_project_name(self, project_name: str | None) -> str | None:
        if project_name:
            return self._normalize_project_name(project_name)
        return self._latest_project_name

    def _normalize_project_name(self, project_name: str) -> str:
        normalized = re.sub(r"[^A-Za-z0-9._-]+", "_", project_name).strip("._-")
        return normalized or "default_project"

    def _task_file_path(self, project_name: str) -> Path:
        return self._tasks_dir / f"{project_name}.json"

    def _task_log_path(self, project_name: str) -> Path:
        return self._tasks_dir / f"{project_name}.log"

    def _save_task(self, response: OdmStatusResponse) -> None:
        task_path = self._task_file_path(response.project_name)
        task_path.write_text(
            json.dumps(response.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _load_saved_tasks(self) -> None:
        newest_time = -1.0
        for task_file in self._tasks_dir.glob("*.json"):
            try:
                response = OdmStatusResponse.model_validate_json(task_file.read_text(encoding="utf-8"))
            except Exception:
                continue
            self._tasks[response.project_name] = response
            task_mtime = task_file.stat().st_mtime
            if task_mtime > newest_time:
                newest_time = task_mtime
                self._latest_project_name = response.project_name

    def _count_images(self, image_dir: Path) -> int:
        return len(
            [
                path
                for path in image_dir.iterdir()
                if path.is_file() and path.suffix.lower() in {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
            ]
        )

    def _has_outputs(self, outputs: OdmOutputFiles) -> bool:
        return any(
            [
                outputs.point_clouds,
                outputs.meshes,
                outputs.orthophotos,
                outputs.models,
                outputs.reconstructions,
                outputs.reports,
            ]
        )

    def _utc_now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _mtime_iso(self, path: Path) -> str | None:
        if not path.exists():
            return None
        return datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat()

    def _reconcile_task_state(self, response: OdmStatusResponse) -> OdmStatusResponse:
        outputs = self._discover_outputs(Path(response.project_dir))
        if response.status not in {"queued", "running"}:
            if self._has_outputs(outputs):
                refreshed_status = self._status_from_outputs(outputs)
                if response.status != refreshed_status or response.outputs != outputs:
                    return response.model_copy(
                        update={
                            "status": refreshed_status,
                            "message": self._message_from_outputs(outputs),
                            "outputs": outputs,
                        }
                    )
            return response

        if self._is_managed_process_alive(response.project_name) or self._is_docker_job_active(response.project_name):
            return response

        if self._has_outputs(outputs):
            status = self._status_from_outputs(outputs, warning=True)
            return response.model_copy(
                update={
                    "status": status,
                    "message": self._message_from_outputs(outputs),
                    "completed_at": response.completed_at or self._utc_now(),
                    "outputs": outputs,
                }
            )
        return response.model_copy(
            update={
                "status": "failed",
                "message": "ODM process stopped unexpectedly before outputs were completed.",
                "completed_at": response.completed_at or self._utc_now(),
                "outputs": outputs,
            }
        )

    def _is_managed_process_alive(self, project_name: str) -> bool:
        process = self._processes.get(project_name)
        return bool(process and process.poll() is None)

    def _is_docker_job_active(self, project_name: str) -> bool:
        result = subprocess.run(
            ["docker", "ps", "--no-trunc", "--format", "{{.Command}}"],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            return False
        return project_name in result.stdout

    def _status_from_outputs(self, outputs: OdmOutputFiles, warning: bool = False) -> str:
        if not self._has_outputs(outputs):
            return "empty"
        if outputs.point_clouds:
            return "completed_with_warnings" if warning else "completed"
        return "partial"

    def _message_from_outputs(self, outputs: OdmOutputFiles, return_code: int | None = None) -> str:
        suffix = f" (exit code {return_code})" if return_code is not None else ""
        if outputs.point_clouds:
            return f"ODM generated usable point-cloud outputs{suffix}."
        if self._has_outputs(outputs):
            return f"ODM has partial outputs, but no dense point cloud is available yet{suffix}."
        return f"No ODM outputs discovered{suffix}."
