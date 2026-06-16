import os
import json
import hashlib
import time
import tempfile
from typing import Optional, Any
from pathlib import Path

class CacheManager:
    def __init__(self, cache_dir: str = "./cache", ttl: int = 3600):
        self.cache_dir = cache_dir
        self.ttl = ttl
        os.makedirs(cache_dir, exist_ok=True)

    def _get_key(self, data: Any) -> str:
        if isinstance(data, str):
            return hashlib.sha256(data.encode()).hexdigest()[:16]
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]

    def _get_cache_path(self, key: str) -> str:
        return os.path.join(self.cache_dir, f"{key}.json")

    def get(self, key: str) -> Optional[Any]:
        cache_path = self._get_cache_path(key)
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return None

        if time.time() - cache_data.get('timestamp', 0) > self.ttl:
            try:
                os.remove(cache_path)
            except OSError:
                pass
            return None

        return cache_data.get('data')

    def set(self, key: str, data: Any):
        cache_path = self._get_cache_path(key)
        cache_data = {
            'timestamp': time.time(),
            'data': data
        }
        # Atomic write: write to temp file, then rename
        fd, tmp_path = tempfile.mkstemp(dir=self.cache_dir, suffix='.tmp')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False)
            os.replace(tmp_path, cache_path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

    def delete(self, key: str):
        cache_path = self._get_cache_path(key)
        try:
            os.remove(cache_path)
        except OSError:
            pass

    def clear(self):
        for file in Path(self.cache_dir).glob("*.json"):
            try:
                file.unlink()
            except OSError:
                pass

    def get_file_cache_key(self, file_path: str, options: dict = None) -> str:
        try:
            mtime = os.path.getmtime(file_path)
        except OSError:
            mtime = 0
        data = f"{file_path}:{mtime}:{json.dumps(options, sort_keys=True) if options else ''}"
        return self._get_key(data)
