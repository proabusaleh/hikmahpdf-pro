"""Cross-PDF text search helpers."""

import os
import fitz


def search_directory(directory, query, case_sensitive=False):
    if not query:
        return []
    if not os.path.isdir(directory):
        raise ValueError("Choose a valid folder.")

    matches = []
    needle = query if case_sensitive else query.lower()
    for name in sorted(os.listdir(directory)):
        if not name.lower().endswith(".pdf"):
            continue
        path = os.path.join(directory, name)
        try:
            with fitz.open(path) as document:
                for index, page in enumerate(document):
                    text = page.get_text("text")
                    candidate = text if case_sensitive else text.lower()
                    if needle in candidate:
                        matches.append({
                            "path": path,
                            "page": index + 1,
                            "snippet": _snippet(text, query, case_sensitive),
                        })
        except Exception:
            continue
    return matches


def _snippet(text, query, case_sensitive):
    candidate = text if case_sensitive else text.lower()
    needle = query if case_sensitive else query.lower()
    index = candidate.find(needle)
    if index < 0:
        return ""
    start = max(0, index - 60)
    end = min(len(text), index + len(query) + 100)
    return text[start:end].replace("\n", " ")
