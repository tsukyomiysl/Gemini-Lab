from pydantic_settings import BaseSettings
from pydantic import field_validator
from pathlib import Path

class FileSettings(BaseSettings):
    ALLOWED_TYPES : set[str] = {"image/jpeg", "image/png", "image/webp"}
    ALLOWED_SIZE : int = 100 * 1024 * 1024
    CHUNK_SIZE : int = 100 * 1024
    UPLOAD_DIR : Path = Path("upload")
    EXT : dict = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}

    @field_validator("UPLOAD_DIR", mode="after")
    @classmethod
    def check_dir(cls, path : Path):
        path.mkdir(parents=True,exist_ok=True)
        return path

f_settings = FileSettings()