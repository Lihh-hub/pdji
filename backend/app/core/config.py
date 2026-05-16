from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_name: str = "PDJI Backend"
    version: str = "0.1.0"
    api_prefix: str = "/api"
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    odm_image_dir_name: str = "images"
    odm_labels_dir_name: str = "labels"
    odm_projects_dir_name: str = "data/odm_projects"
    artifacts_dir_name: str = "artifacts"
    frontend_dir_name: str = "frontend"
    cors_origins: list[str] = ["http://127.0.0.1:5173", "http://localhost:5173"]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[3]

    @property
    def images_dir(self) -> Path:
        return self.project_root / self.odm_image_dir_name

    @property
    def labels_dir(self) -> Path:
        return self.project_root / self.odm_labels_dir_name

    @property
    def odm_projects_dir(self) -> Path:
        return self.project_root / self.odm_projects_dir_name

    @property
    def artifacts_dir(self) -> Path:
        return self.project_root / self.artifacts_dir_name

    @property
    def frontend_dir(self) -> Path:
        return self.project_root / self.frontend_dir_name


@lru_cache
def get_settings() -> Settings:
    return Settings()

