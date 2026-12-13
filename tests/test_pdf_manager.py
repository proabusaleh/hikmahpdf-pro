"""Tests for the PDF manager (file loading / page management)."""

import fitz

from src.core.pdf_manager import PDFManager


class TestPDFManager:
    def test_open_and_properties(self, sample_pdf):
        mgr = PDFManager()
        mgr.open_pdf(sample_pdf)
        assert mgr.is_loaded
        assert mgr.page_count == 3
        assert mgr.base_name == "sample"
        mgr.close()
        assert not mgr.is_loaded

    def test_duplicate_page(self, sample_pdf):
        mgr = PDFManager()
        mgr.open_pdf(sample_pdf)
        mgr.duplicate_page(0)
        assert mgr.page_count == 4
        mgr.duplicate_page(mgr.page_count - 1)  # duplicate last page
        assert mgr.page_count == 5
        mgr.close()

    def test_delete_page(self, sample_pdf):
        mgr = PDFManager()
        mgr.open_pdf(sample_pdf)
        mgr.delete_page(0)
        assert mgr.page_count == 2
        mgr.close()

    def test_save_pdf(self, sample_pdf, tmp_path):
        mgr = PDFManager()
        mgr.open_pdf(sample_pdf)
        out = str(tmp_path / "copy.pdf")
        mgr.save_pdf(out)
        assert fitz.open(out).page_count == 3
        mgr.close()

    def test_get_metadata(self, sample_pdf):
        mgr = PDFManager()
        mgr.open_pdf(sample_pdf)
        assert isinstance(mgr.get_metadata(), dict)
        mgr.close()

    def test_open_corrupt_pdf_preserves_loaded_document(self, sample_pdf, tmp_path):
        mgr = PDFManager()
        mgr.open_pdf(sample_pdf)
        corrupt = tmp_path / "corrupt.pdf"
        corrupt.write_bytes(b"not a pdf")

        try:
            mgr.open_pdf(str(corrupt))
        except Exception:
            pass

        assert mgr.is_loaded
        assert mgr.page_count == 3
        assert mgr.current_path == sample_pdf
        mgr.close()
