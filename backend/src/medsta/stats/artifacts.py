"""图表和派生表的文件名。"""

import uuid
from pathlib import Path


def artifact_path(directory: Path, name: str) -> Path:
    """保留首次运行的文件名，后续同名产物使用独立文件。"""
    path = directory / name
    return directory / f"{uuid.uuid4().hex}_{name}" if path.exists() else path
