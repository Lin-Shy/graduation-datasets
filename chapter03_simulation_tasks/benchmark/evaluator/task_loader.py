from __future__ import annotations
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        import yaml
        return yaml.safe_load(text)


def dump(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def safe_path(root, relative):
    root = Path(root).resolve()
    path = root / relative
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError(f"unsafe relative path: {relative}")
    if not path.resolve().is_relative_to(root):
        raise ValueError(f"path escapes root: {relative}")
    # Reject even in-root symlinks, so manifests cannot hide private input aliases.
    current = path
    while current != root:
        if current.is_symlink():
            raise ValueError(f"symlink forbidden: {relative}")
        current = current.parent
    return path


def tasks(root=ROOT):
    return [load(path) for path in sorted(Path(root).glob("tasks/*/task.yaml"))]


def task(task_id, root=ROOT):
    if not isinstance(task_id, str) or not __import__("re").fullmatch(r"(?:A\d{2}|B\d{2}-[12])", task_id):
        raise ValueError("invalid task ID")
    return load(safe_path(root, f"tasks/{task_id}/task.yaml"))
