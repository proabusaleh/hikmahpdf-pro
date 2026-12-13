import os

import fitz

from src.core.pdf_manager import PDFManager
from src.core.editor import PDFEditor
from src.utils.document_history import DocumentHistory
from src.utils.search import search_directory


def test_document_history_undo_redo(sample_pdf):
    document = fitz.open(sample_pdf)
    history = DocumentHistory()
    history.snapshot(document)
    document.insert_page(0)
    restored = history.undo(document)

    assert restored is not None
    assert restored.page_count == 3
    document.close()
    restored.close()


def test_pdf_manager_backup_creation(sample_pdf):
    manager = PDFManager()
    manager.open_pdf(sample_pdf)
    backup = manager.create_backup()

    assert backup is not None
    assert os.path.isfile(backup)
    manager.close()


def test_add_wrapped_text(sample_doc):
    lines = PDFEditor.add_wrapped_text(
        sample_doc,
        0,
        20,
        300,
        "This text should wrap across several words",
        width=100,
        fontsize=10,
    )

    assert lines > 1
    assert "This" in sample_doc[0].get_text()


def test_search_directory(tmp_path):
    path = tmp_path / "one.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Needle in a PDF")
    document.save(str(path))
    document.close()

    results = search_directory(str(tmp_path), "needle")

    assert len(results) == 1
    assert results[0]["page"] == 1
