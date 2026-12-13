"""Local crash-recovery backups."""

import os
import time
from glob import glob

from src.utils.helpers import config_dir


class BackupManager:
    def __init__(self, max_backups=10):
        self.directory = os.path.join(config_dir(), "backups")
        os.makedirs(self.directory, exist_ok=True)
        self.max_backups = max_backups

    def create(self, document, source_path=None):
        if document is None:
            return None
        name = os.path.splitext(os.path.basename(source_path or "document"))[0]
        safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in name)
        timestamp = time.strftime("%Y%m%d-%H%M%S")
        path = os.path.join(self.directory, f"{safe_name}-{timestamp}-{os.getpid()}.pdf")
        document.save(path, garbage=3, deflate=True)
        self._prune()
        return path

    def list_backups(self):
        return sorted(glob(os.path.join(self.directory, "*.pdf")), reverse=True)

    def _prune(self):
        for path in sorted(glob(os.path.join(self.directory, "*.pdf")))[:-self.max_backups]:
            try:
                os.remove(path)
            except OSError:
                pass
