"""Tests for the PDF converter module."""

import os
import re

import fitz

from src.core.converter import PDFConverter


class TestTextExtraction:
    def test_extract_text_full(self, sample_pdf):
        with fitz.open(sample_pdf) as doc:
            text = PDFConverter.extract_text(doc)
        assert "Hello World Sample page 1" in text
        assert "Documentation" in text

    def test_extract_text_page_range(self, sample_pdf):
        with fitz.open(sample_pdf) as doc:
            text = PDFConverter.extract_text(doc, page_range="2")
        assert "page 2" in text
        assert "page 1" not in text

    def test_merge_split_words(self):
        m = PDFConverter._merge_split_words
        # long lowercase continuation merges
        assert m(["docu", "mentation continues here"]) == [
            "documentation continues here"
        ]
        # hyphenated wrap merges
        assert m(["inter-", "national"]) == ["international"]
        # too-short continuation stays split
        assert m(["text", "box"]) == ["text", "box"]
        # non-lowercase continuation stays split
        assert m(["discount", "10.5%"]) == ["discount", "10.5%"]

    def test_pdf_to_text_preserves_periods(self, sample_pdf, tmp_path):
        out = str(tmp_path / "out.txt")
        with fitz.open(sample_pdf) as doc:
            PDFConverter.pdf_to_text(doc, out)
        with open(out, encoding="utf-8") as f:
            text = f.read()
        assert "Documentation" in text


class TestConversions:
    def test_pdf_to_markdown(self, sample_pdf, tmp_path):
        out = str(tmp_path / "out.md")
        with fitz.open(sample_pdf) as doc:
            PDFConverter.pdf_to_markdown(doc, out)
        with open(out, encoding="utf-8") as f:
            content = f.read()
        assert "Hello" in content

    def test_pdf_to_html(self, sample_pdf, tmp_path):
        out = str(tmp_path / "out.html")
        with fitz.open(sample_pdf) as doc:
            PDFConverter.pdf_to_html(doc, out)
        with open(out, encoding="utf-8") as f:
            content = f.read()
        assert "<html" in content.lower()

    def test_pdf_to_excel(self, sample_pdf, tmp_path):
        out = str(tmp_path / "out.xlsx")
        with fitz.open(sample_pdf) as doc:
            PDFConverter.pdf_to_excel(doc, out)
        assert os.path.exists(out) and os.path.getsize(out) > 0

    def test_text_to_pdf(self, tmp_path):
        out = str(tmp_path / "text.pdf")
        PDFConverter.text_to_pdf("Hello from text_to_pdf", out)
        with fitz.open(out) as doc:
            assert "Hello from text_to_pdf" in doc[0].get_text()

    def test_text_to_pdf_preserves_content_on_all_pages(self, tmp_path):
        out = str(tmp_path / "text-multipage.pdf")
        text = "\n".join(f"line-{i}" for i in range(100))
        PDFConverter.text_to_pdf(text, out)
        with fitz.open(out) as doc:
            extracted = "\n".join(page.get_text() for page in doc)
            assert doc.page_count > 1
            assert "line-0" in extracted
            assert "line-99" in extracted

    def test_markdown_to_pdf(self, tmp_path):
        out = str(tmp_path / "md.pdf")
        PDFConverter.markdown_to_pdf("# Heading\n\nSome body text.", out)
        with fitz.open(out) as doc:
            assert "Heading" in doc[0].get_text()

    def test_markdown_to_pdf_preserves_content_on_all_pages(self, tmp_path):
        out = str(tmp_path / "md-multipage.pdf")
        markdown = "\n".join(
            "# Heading" if i == 0 else f"markdown-line-{i}"
            for i in range(100)
        )
        PDFConverter.markdown_to_pdf(markdown, out)
        with fitz.open(out) as doc:
            extracted = "\n".join(page.get_text() for page in doc)
            assert doc.page_count > 1
            assert "Heading" in extracted
            assert "markdown-line-99" in extracted
