"""PDF Document Manager - Handles opening, saving, and managing PDF state."""

import fitz  # PyMuPDF
import os
from typing import Optional

from src.utils.document_history import DocumentHistory
from src.utils.backups import BackupManager


class PDFManager:
    """Manages the currently loaded PDF document."""

    def __init__(self):
        self._document: Optional[fitz.Document] = None
        self._current_path: Optional[str] = None
        self.history = DocumentHistory()
        self.backups = BackupManager()
        self.dirty = False

    @property
    def document(self) -> Optional[fitz.Document]:
        return self._document

    @property
    def current_path(self) -> Optional[str]:
        return self._current_path

    @property
    def is_loaded(self) -> bool:
        return self._document is not None and self._document.page_count > 0

    @property
    def page_count(self) -> int:
        if self._document:
            return self._document.page_count
        return 0

    @property
    def base_name(self) -> str:
        """Base filename of the current document (no extension)."""
        if self._current_path:
            return os.path.splitext(os.path.basename(self._current_path))[0]
        return "document"

    def open_pdf(self, filepath: str, password: str = ""):
        """Open a PDF file."""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        replacement = fitz.open(filepath)
        if replacement.needs_pass:
            if not password or not replacement.authenticate(password):
                replacement.close()
                raise ValueError("Password required")

        if self._document:
            self._document.close()
        self._document = replacement
        self._current_path = filepath
        self.history.clear()
        self.dirty = False
        self.create_backup()

    def open_stream(self, data: bytes, filepath: str):
        if self._document:
            self._document.close()
        replacement = fitz.open(stream=data, filetype="pdf")
        self._document = replacement
        self._current_path = filepath
        self.history.clear()
        self.dirty = False

    def save_pdf(self, filepath: str):
        """Save the current document to a file."""
        if not self._document:
            raise ValueError("No document loaded")

        self.create_backup()
        # If saving to same file, use incremental save or save to temp
        if filepath == self._current_path:
            self._document.saveIncr()
        else:
            self._document.save(filepath, garbage=4, deflate=True, clean=True)
            self._current_path = filepath
        self.dirty = False

    def snapshot(self):
        self.history.snapshot(self._document)

    def undo(self):
        restored = self.history.undo(self._document)
        if restored is None:
            return False
        self._document.close()
        self._document = restored
        self.dirty = True
        return True

    def redo(self):
        restored = self.history.redo(self._document)
        if restored is None:
            return False
        self._document.close()
        self._document = restored
        self.dirty = True
        return True

    def mark_dirty(self):
        self.snapshot()
        self.dirty = True

    def create_backup(self):
        return self.backups.create(self._document, self._current_path)

    def close(self):
        """Close the current document."""
        if self._document:
            self._document.close()
            self._document = None
            self._current_path = None

    def delete_page(self, page_index: int):
        """Delete a page from the document."""
        if not self._document:
            raise ValueError("No document loaded")
        if page_index < 0 or page_index >= self._document.page_count:
            raise IndexError(f"Page index {page_index} out of range")
        self._document.delete_page(page_index)

    def duplicate_page(self, page_index: int):
        """Duplicate a page and insert it after the original."""
        if not self._document:
            raise ValueError("No document loaded")
        if page_index < 0 or page_index >= self._document.page_count:
            raise IndexError(f"Page index {page_index} out of range")

        # Copy the page; -1 appends after the last page
        to = -1 if page_index == self._document.page_count - 1 else page_index + 1
        self._document.copy_page(page_index, to)

    def get_metadata(self) -> dict:
        """Get document metadata."""
        if not self._document:
            return {}
        return {
            "title": self._document.metadata.get("title", ""),
            "author": self._document.metadata.get("author", ""),
            "subject": self._document.metadata.get("subject", ""),
            "creator": self._document.metadata.get("creator", ""),
            "pages": self._document.page_count,
            "file_size": os.path.getsize(self._current_path) if self._current_path else 0,
        }