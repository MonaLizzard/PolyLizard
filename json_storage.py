"""Small helpers for safe, atomic JSON persistence."""
import json
from pathlib import Path


def write_json_atomic(path, data, logger, error_message, *, indent=None, separators=None):
    """Write JSON through a temporary sibling file, then atomically replace the target."""
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_file = path.with_suffix(".tmp")
        with temporary_file.open("w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=indent,
                separators=separators,
            )
        temporary_file.replace(path)
    except OSError:
        logger.exception(error_message)


def read_json_dict(path, logger, error_message):
    """Read a JSON object; return an empty dict for missing or invalid files."""
    path = Path(path)
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except (json.JSONDecodeError, OSError):
        logger.exception(error_message)
        return {}
