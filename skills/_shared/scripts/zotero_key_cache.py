"""Remember Zotero local API keys across runs.

Zotero 10 shows its authorization dialog on every POST /api/local/authorize, even after
"Always Allow": that button only makes the returned key permanent, and keeping the key is
the caller's job. Without this cache each run of a script prompts again and leaves one more
permanent key in Zotero's localAPIKeys.json.

Keys are stored per Zotero instance (Zotero-Server-ID) and app name in
~/.config/arch-reading-skills/zotero-local-api-keys.json (mode 0600). Only remembered
("Always Allow") keys are cached; single-use keys are never written. Set
ARCH_READING_ZOTERO_KEYS to use another file (tests do).
"""

from __future__ import annotations

import json
import os
from pathlib import Path

ENV_VAR = "ARCH_READING_ZOTERO_KEYS"
DEFAULT_PATH = Path("~/.config/arch-reading-skills/zotero-local-api-keys.json")


def _path() -> Path:
    return Path(os.environ.get(ENV_VAR) or DEFAULT_PATH).expanduser()


def _load() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def get(server_id: str, app_name: str) -> str | None:
    key = _load().get(server_id, {}).get(app_name)
    return key if isinstance(key, str) and key else None


def put(server_id: str, app_name: str, key: str) -> None:
    data = _load()
    data.setdefault(server_id, {})[app_name] = key
    try:
        _save(data)
    except OSError:
        pass  # caching is best effort; the write itself already succeeded or will


def forget(server_id: str, app_name: str) -> None:
    data = _load()
    if data.get(server_id, {}).pop(app_name, None) is not None:
        try:
            _save(data)
        except OSError:
            pass
