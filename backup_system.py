import copy
import datetime
import glob
import json
import os
import re
import tempfile
from typing import Any, Dict, List, Optional, Tuple

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.environ.get("IBSA_DB_FILE", os.path.join(BASE_DIR, "data", "_db.json"))
BACKUP_DIR = os.environ.get("IBSA_BACKUP_DIR", os.path.join(BASE_DIR, "backups"))
MAX_AUTO_BACKUPS = int(os.environ.get("IBSA_MAX_BACKUPS", "30"))


def _ensure_dirs() -> None:
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    os.makedirs(BACKUP_DIR, exist_ok=True)


def _atomic_write_json(target_path: str, payload: Any) -> None:
    _ensure_dirs()
    parent = os.path.dirname(target_path)
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp_", suffix=".json", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, target_path)
    except Exception:
        if os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
        raise


def _read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_current_db() -> Dict[str, Any]:
    if not os.path.exists(DATA_FILE):
        return {
            "config": {},
            "users": [],
            "items": [],
            "stock": [],
            "sales": [],
            "credits": [],
            "notifications": [],
        }
    data = _read_json(DATA_FILE)
    return data if isinstance(data, dict) else {"raw": data}


def _prune_old_backups(keep: int = MAX_AUTO_BACKUPS) -> None:
    if keep <= 0:
        return
    files = sorted(
        glob.glob(os.path.join(BACKUP_DIR, "backup_*.json")),
        key=lambda p: os.path.getmtime(p),
        reverse=True,
    )
    for old_path in files[keep:]:
        try:
            os.remove(old_path)
        except OSError:
            pass


def create_backup(
    db_data: Optional[Dict[str, Any]] = None,
    label: str = "manual",
    keep: int = MAX_AUTO_BACKUPS,
) -> Dict[str, Any]:
    _ensure_dirs()
    payload_db = copy.deepcopy(db_data) if db_data is not None else load_current_db()
    now = datetime.datetime.now()
    stamp = now.strftime("%Y-%m-%d_%H-%M-%S")
    safe_label = re.sub(r"[^a-zA-Z0-9_-]+", "_", (label or "backup").strip())[:24] or "backup"
    filename = f"backup_{stamp}_{safe_label}.json"
    full_path = os.path.join(BACKUP_DIR, filename)

    envelope = {
        "system": "Ibsa Afran Qallo - Commerce System",
        "created_at": now.isoformat(timespec="seconds"),
        "label": safe_label,
        "data": payload_db,
    }
    _atomic_write_json(full_path, envelope)
    _prune_old_backups(keep=keep)

    return {
        "filename": filename,
        "path": full_path,
        "created_at": envelope["created_at"],
        "label": safe_label,
        "size_bytes": os.path.getsize(full_path),
    }


def list_backups() -> List[Dict[str, Any]]:
    _ensure_dirs()
    pattern = os.path.join(BACKUP_DIR, "backup_*.json")
    paths = sorted(glob.glob(pattern), key=lambda p: os.path.getmtime(p), reverse=True)
    result: List[Dict[str, Any]] = []
    for p in paths:
        try:
            stat = os.stat(p)
            created_at = datetime.datetime.fromtimestamp(stat.st_mtime).isoformat(timespec="seconds")
            label = "snapshot"
            try:
                meta = _read_json(p)
                if isinstance(meta, dict):
                    created_at = meta.get("created_at") or created_at
                    label = meta.get("label") or label
            except Exception:
                pass
            result.append(
                {
                    "filename": os.path.basename(p),
                    "path": p,
                    "created_at": created_at,
                    "label": label,
                    "size_bytes": stat.st_size,
                }
            )
        except OSError:
            continue
    return result


def _extract_db_from_payload(raw_obj: Any) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    if not isinstance(raw_obj, dict):
        return False, None, "Backup JSON must be a JSON object."
    if "data" in raw_obj and isinstance(raw_obj["data"], dict):
        return True, raw_obj["data"], "OK"
    expected_keys = {"items", "stock", "sales", "credits", "users", "config"}
    if expected_keys.intersection(raw_obj.keys()):
        return True, raw_obj, "OK"
    return False, None, "Unrecognized backup schema."


def restore_from_file(filename: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    _ensure_dirs()
    safe_name = os.path.basename(filename or "")
    if not safe_name or not re.fullmatch(r"backup_[a-zA-Z0-9_.-]+\.json", safe_name):
        return False, "Invalid backup filename.", None

    target_backup = os.path.join(BACKUP_DIR, safe_name)
    if not os.path.exists(target_backup):
        return False, "Backup file not found.", None

    try:
        parsed = _read_json(target_backup)
    except Exception as exc:
        return False, f"Failed to read backup file: {exc}", None

    ok, restored_db, reason = _extract_db_from_payload(parsed)
    if not ok or restored_db is None:
        return False, reason, None

    # Always snapshot current state before overwriting
    if os.path.exists(DATA_FILE):
        try:
            create_backup(load_current_db(), label="pre_restore")
        except Exception:
            pass

    _atomic_write_json(DATA_FILE, restored_db)
    return True, f"Restored successfully from {safe_name}.", restored_db


def restore_from_uploaded_bytes(raw_bytes: bytes) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    _ensure_dirs()
    try:
        parsed = json.loads(raw_bytes.decode("utf-8"))
    except Exception as exc:
        return False, f"Invalid JSON upload: {exc}", None

    ok, restored_db, reason = _extract_db_from_payload(parsed)
    if not ok or restored_db is None:
        return False, reason, None

    if os.path.exists(DATA_FILE):
        try:
            create_backup(load_current_db(), label="pre_restore_upload")
        except Exception:
            pass

    _atomic_write_json(DATA_FILE, restored_db)
    info = create_backup(restored_db, label="uploaded_restore")
    return True, f"Uploaded backup restored ({info['filename']}).", restored_db


if __name__ == "__main__":
    snap = create_backup(label="cli_check")
    print("Backup created:", snap)
    print("Total backups:", len(list_backups()))
