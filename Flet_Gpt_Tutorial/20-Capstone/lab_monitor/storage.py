import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone

DATA = Path(os.environ.get('LAB_CLIENT_DIR', 'data/client'))

def save_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as f:
            temporary = Path(f.name)
            json.dump(value, f, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)

def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (FileNotFoundError, json.JSONDecodeError, UnicodeError):
        return default

def save_cache(path, records):
    save_json(path, {'version': 1, 'saved_at': datetime.now(timezone.utc).isoformat(), 'records': records})

def load_cache(path):
    value = load_json(path, None)
    if not isinstance(value, dict) or value.get('version') != 1 or not isinstance(value.get('saved_at'), str):
        return None
    rows = value.get('records')
    if not isinstance(rows, list) or not all(isinstance(d, dict) and all(isinstance(d.get(k), str) for k in ('id','name','kind')) and isinstance(d.get('online'), bool) for d in rows):
        return None
    return value
