"""Shared path configuration and input validation for the release repository."""

from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # Allows repository self-checks before dependencies are installed.
    yaml = None


REPOSITORY_ROOT = Path(__file__).resolve().parent


class DataRequirementError(RuntimeError):
    """Raised when a licensed or user-supplied input is unavailable."""


def _read_mapping(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    if yaml is not None:
        return yaml.safe_load(text) or {}
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError(f"Unsupported configuration line: {raw_line}")
        values[key.strip()] = value.strip().strip("\"'")
    return values


def load_paths(
    config_path: Path | None = None,
    repository_root: Path = REPOSITORY_ROOT,
) -> dict[str, Path]:
    """Load local paths, resolving relative values against the repository root."""
    path = config_path or repository_root / "config" / "paths.yml"
    if not path.exists():
        path = repository_root / "config" / "paths.example.yml"
    values = _read_mapping(path)
    resolved: dict[str, Path] = {}
    for key, value in values.items():
        candidate = Path(str(value))
        resolved[key] = candidate if candidate.is_absolute() else repository_root / candidate
    return resolved


def require_file(path: Path, description: str) -> Path:
    """Return an existing file or raise a descriptive data requirement error."""
    if not path.is_file():
        raise DataRequirementError(f"Missing {description}: {path}")
    return path


def require_directory(path: Path, description: str) -> Path:
    """Return an existing directory or raise a descriptive data requirement error."""
    if not path.is_dir():
        raise DataRequirementError(f"Missing {description}: {path}")
    return path


def ensure_output_directory(path: Path) -> Path:
    """Create and return an output directory."""
    path.mkdir(parents=True, exist_ok=True)
    return path
