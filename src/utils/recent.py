"""Recent Files Manager"""

import json
import os

from src.utils.helpers import config_dir


class RecentFiles:
    """Persist and retrieve a list of recently opened PDF files."""

    MAX_FILES = 10
    _path = None

    def __init__(self):
        if RecentFiles._path is None:
            RecentFiles._path = os.path.join(config_dir(), "recent.json")
        self.path = RecentFiles._path

    def _load(self) -> list:
        try:
            if not os.path.exists(self.path):
                return []
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return [p for p in data if isinstance(p, str)]
        except Exception:
            return []

    def _save(self, files: list):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(files, f, indent=2)
        except Exception:
            pass

    def get(self) -> list:
        """Return recent files (most recent first)."""
        return self._load()

    def add(self, path: str):
        """Add a file to the top of the recent list."""
        try:
            path = os.path.abspath(path)
        except Exception:
            return
        files = self._load()
        files = [p for p in files if p != path]
        files.insert(0, path)
        self._save(files[: self.MAX_FILES])

    def remove(self, path: str):
        """Remove a file from the recent list."""
        files = self._load()
        files = [p for p in files if p != path]
        self._save(files)

    def clear(self):
        """Clear all recent files."""
        self._save([])
