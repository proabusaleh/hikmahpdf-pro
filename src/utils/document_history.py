"""In-memory undo and redo snapshots for the active PDF."""

import fitz


class DocumentHistory:
    def __init__(self, limit: int = 30):
        self.limit = limit
        self.undo_stack = []
        self.redo_stack = []

    def snapshot(self, document):
        if document is None:
            return
        data = document.tobytes(garbage=3, deflate=True)
        if self.undo_stack and self.undo_stack[-1] == data:
            return
        self.undo_stack.append(data)
        if len(self.undo_stack) > self.limit:
            self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self, document):
        if not self.undo_stack or document is None:
            return None
        current = document.tobytes(garbage=3, deflate=True)
        previous = self.undo_stack.pop()
        self.redo_stack.append(current)
        restored = fitz.open(stream=previous, filetype="pdf")
        return restored

    def redo(self, document):
        if not self.redo_stack or document is None:
            return None
        current = document.tobytes(garbage=3, deflate=True)
        following = self.redo_stack.pop()
        self.undo_stack.append(current)
        restored = fitz.open(stream=following, filetype="pdf")
        return restored

    def clear(self):
        self.undo_stack.clear()
        self.redo_stack.clear()
