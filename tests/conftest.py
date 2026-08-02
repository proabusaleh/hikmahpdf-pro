"""Shared fixtures for the PDF Studio Pro test suite."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fitz
import pytest


@pytest.fixture
def sample_pdf(tmp_path):
    """Create a small 3-page PDF with known text and bookmarks."""
    path = tmp_path / "sample.pdf"
    doc = fitz.open()
    for i in range(3):
        page = doc.new_page(width=300, height=400)
        page.insert_text((72, 100), f"Hello World Sample page {i + 1}", fontsize=14)
        page.insert_text((72, 130), "Documentation lives here", fontsize=12)
    doc.set_toc([[1, "Chapter 1", 1], [1, "Chapter 2", 2]])
    doc.save(str(path))
    doc.close()
    return str(path)


@pytest.fixture
def sample_doc(sample_pdf):
    """Open the sample PDF for in-memory operations."""
    doc = fitz.open(sample_pdf)
    yield doc
    doc.close()
