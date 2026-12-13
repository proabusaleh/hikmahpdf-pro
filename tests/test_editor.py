"""Tests for the core PDF editing engine."""

import re

import fitz
import pytest

from src.core.editor import PDFEditor


class TestTextOperations:
    def test_find_replace(self, sample_doc):
        count = PDFEditor.find_replace(sample_doc, "World", "Universe")
        assert count >= 3
        assert "Universe" in sample_doc[0].get_text()
        assert "World" not in sample_doc[0].get_text()

    def test_redact_text(self, sample_doc):
        count = PDFEditor.redact_text(sample_doc, ["Hello"])
        assert count >= 3
        assert "Hello" not in sample_doc[0].get_text()

    def test_redact_regex(self, sample_doc):
        count = PDFEditor.redact_regex(sample_doc, r"\d+")
        assert count >= 3
        all_text = "".join(
            sample_doc[i].get_text() for i in range(sample_doc.page_count)
        )
        assert re.search(r"\d", all_text) is None

    def test_word_char_count(self, sample_doc):
        words, chars = PDFEditor.word_char_count(sample_doc)
        assert words > 0 and chars > 0

    def test_add_text(self, sample_doc):
        PDFEditor.add_text(
            sample_doc, 0, 20, 300, "Inserted Marker", fontsize=14
        )
        assert "Inserted Marker" in sample_doc[0].get_text()

    def test_highlight_matches_respects_case(self, sample_doc):
        count = PDFEditor.highlight_matches(
            sample_doc, "Hello", match_case=True
        )
        assert count >= 1
        count = PDFEditor.highlight_matches(
            sample_doc, "HELLO", match_case=True
        )
        assert count == 0


class TestEncryption:
    @pytest.mark.parametrize("aes_256", [True, False])
    def test_encrypt_pdf(self, sample_doc, tmp_path, aes_256):
        out = str(tmp_path / ("encrypted256.pdf" if aes_256 else "encrypted128.pdf"))

        PDFEditor.encrypt_pdf(
            sample_doc,
            out,
            "user-password",
            "owner-password",
            aes_256=aes_256,
            allow_print=True,
            allow_copy=False,
            allow_edit=True,
            allow_annotate=False,
        )

        with fitz.open(out) as encrypted:
            assert encrypted.needs_pass
            assert encrypted.authenticate("user-password") > 0
            assert encrypted.permissions & fitz.PDF_PERM_PRINT
            assert not encrypted.permissions & fitz.PDF_PERM_COPY
            assert encrypted.permissions & fitz.PDF_PERM_MODIFY
            assert not encrypted.permissions & fitz.PDF_PERM_ANNOTATE

    def test_encrypt_pdf_with_no_permissions(self, sample_doc, tmp_path):
        out = str(tmp_path / "restricted.pdf")

        PDFEditor.encrypt_pdf(
            sample_doc,
            out,
            "secret",
            "owner",
            allow_print=False,
            allow_copy=False,
            allow_edit=False,
            allow_annotate=False,
        )

        with fitz.open(out) as encrypted:
            assert encrypted.authenticate("secret") > 0
            assert not encrypted.permissions & fitz.PDF_PERM_PRINT
            assert not encrypted.permissions & fitz.PDF_PERM_COPY
            assert not encrypted.permissions & fitz.PDF_PERM_MODIFY
            assert not encrypted.permissions & fitz.PDF_PERM_ANNOTATE


class TestAnnotations:
    def test_add_and_clear_annotations(self, sample_doc):
        kinds = ["highlight", "underline", "strikeout", "squiggly",
                 "rect", "circle", "line", "arrow", "note", "stamp"]
        for kind in kinds:
            PDFEditor.add_annotation(
                sample_doc, 0, kind, text="Sample", color=(1, 0, 0)
            )
        assert len(list(sample_doc[0].annots() or [])) >= len(kinds)

        count = PDFEditor.clear_annotations(sample_doc)
        assert count >= len(kinds)
        assert list(sample_doc[0].annots() or []) == []

    def test_clear_highlights(self, sample_doc, tmp_path):
        PDFEditor.add_annotation(sample_doc, 0, "highlight", text="Sample")
        PDFEditor.add_annotation(sample_doc, 0, "note", text="Sample")
        count = PDFEditor.clear_highlights(sample_doc)
        assert count >= 1
        out = str(tmp_path / "cleared.pdf")
        sample_doc.save(out)
        with fitz.open(out) as reopened:
            types = [a.type[1] for a in reopened[0].annots() or []]
        assert types == ["Text"]

    def test_remove_annotations_by_type(self, sample_doc, tmp_path):
        PDFEditor.add_annotation(sample_doc, 0, "rect")
        PDFEditor.add_annotation(
            sample_doc, 0, "ink", points=[(10, 10), (20, 20)]
        )
        count = PDFEditor.remove_annotations(sample_doc, annot_type="Ink")
        assert count == 1
        out = str(tmp_path / "removed.pdf")
        sample_doc.save(out)
        with fitz.open(out) as reopened:
            types = [a.type[1] for a in reopened[0].annots() or []]
        assert types == ["Square"]


class TestImageOperations:
    def test_insert_and_remove_image(self, sample_doc, tmp_path):
        img_path = tmp_path / "pixel.png"
        from PIL import Image

        Image.new("RGBA", (32, 32), (255, 0, 0, 255)).save(img_path)
        rect = PDFEditor.insert_image(
            sample_doc, 0, str(img_path), scale=0.5
        )
        assert rect is not None and len(rect) == 4
        PDFEditor.remove_image(sample_doc, 0, tuple(rect))
        assert sample_doc[0].get_images() == []

    def test_extract_images(self, sample_doc, tmp_path):
        img_path = tmp_path / "pixel.png"
        from PIL import Image

        Image.new("RGBA", (32, 32), (255, 0, 0, 255)).save(img_path)
        PDFEditor.insert_image(sample_doc, 0, str(img_path), scale=0.5)
        out_dir = tmp_path / "imgs"
        out_dir.mkdir()
        count = PDFEditor.extract_images(sample_doc, str(out_dir))
        assert count >= 1
        assert len(list(out_dir.iterdir())) >= 1


class TestPageOperations:
    def test_reverse_pages(self, sample_doc):
        before = [sample_doc[i].get_text()[:5] for i in range(3)]
        PDFEditor.reverse_pages(sample_doc)
        after = [sample_doc[i].get_text()[:5] for i in range(3)]
        assert after == before[::-1]

    def test_extract_pages(self, sample_doc, tmp_path):
        out = str(tmp_path / "extracted.pdf")
        PDFEditor.extract_pages(sample_doc, [1, 2], out)
        with fitz.open(out) as doc:
            assert doc.page_count == 2

    def test_reorder_pages(self, sample_doc):
        PDFEditor.reorder_pages(sample_doc, [2, 0, 1])
        assert sample_doc.page_count == 3

    def test_crop_pages(self, sample_doc):
        PDFEditor.crop_pages(sample_doc, left=10, top=10, right=10, bottom=10)
        assert sample_doc[0].cropbox.width < 300

    def test_resize_pages(self, sample_doc):
        PDFEditor.resize_pages(sample_doc, 600, 800)
        assert sample_doc[0].rect.width == 600

    def test_replace_page(self, sample_doc, tmp_path):
        src = tmp_path / "src.pdf"
        d = fitz.open()
        page = d.new_page(width=200, height=200)
        page.insert_text((20, 50), "SRC REPLACEMENT CONTENT", fontsize=12)
        d.save(str(src))
        d.close()
        PDFEditor.replace_page(sample_doc, 0, str(src))
        assert "SRC REPLACEMENT" in sample_doc[0].get_text()

    def test_split_pdf_ranges(self, sample_doc, tmp_path):
        count = PDFEditor.split_pdf_ranges(
            sample_doc, str(tmp_path), [(0, 1), (2, 2)]
        )
        assert count == 2
        assert (tmp_path / "part_001.pdf").exists()
        assert (tmp_path / "part_002.pdf").exists()

    def test_split_pdf_by_size(self, sample_doc, tmp_path):
        count = PDFEditor.split_pdf_by_size(sample_doc, str(tmp_path), 10)
        assert count >= 1


class TestBookmarks:
    def test_bookmarks_roundtrip(self, sample_doc):
        toc = PDFEditor.get_bookmarks(sample_doc)
        assert toc == [[1, "Chapter 1", 1], [1, "Chapter 2", 2]]

        PDFEditor.set_bookmarks(sample_doc, [[1, "Renamed", 2]])
        assert PDFEditor.get_bookmarks(sample_doc) == [[1, "Renamed", 2]]

    def test_export_import_bookmarks(self, sample_doc, tmp_path):
        txt = str(tmp_path / "marks.txt")
        PDFEditor.export_bookmarks(sample_doc, txt)
        with open(txt, encoding="utf-8") as f:
            content = f.read()
        assert "Chapter 1" in content

        PDFEditor.set_bookmarks(sample_doc, [])
        PDFEditor.import_bookmarks(sample_doc, txt)
        assert len(PDFEditor.get_bookmarks(sample_doc)) == 2


class TestMetadata:
    def test_update_and_strip_metadata(self, sample_doc):
        PDFEditor.update_metadata(sample_doc, title="My Title", author="Me")
        assert sample_doc.metadata.get("title") == "My Title"
        PDFEditor.strip_metadata(sample_doc)
        assert not sample_doc.metadata.get("title")


class TestForms:
    def test_form_roundtrip(self, sample_doc, tmp_path):
        PDFEditor.add_form_field(
            sample_doc, 0, "text", "name", (50, 50, 150, 80)
        )
        fields = PDFEditor.list_form_fields(sample_doc)
        assert any(f["name"] == "name" for f in fields)

        PDFEditor.fill_form(sample_doc, {"name": "Alice"})
        PDFEditor.reset_form(sample_doc)
        PDFEditor.flatten_forms(sample_doc, str(tmp_path / "flat.pdf"))
        assert fitz.open(str(tmp_path / "flat.pdf")).page_count >= 1


class TestWatermark:
    @staticmethod
    def _flat_text(page) -> str:
        return "".join(page.get_text().split())

    def test_text_watermark(self, sample_doc):
        PDFEditor.add_watermark(
            sample_doc, "CONFIDENTIAL",
            page_range="1", font_size=16, rotate=0, opacity=0.5,
        )
        assert "CONFIDENTIAL" in self._flat_text(sample_doc[0])

    def test_tiled_watermark(self, sample_doc):
        PDFEditor.add_watermark(
            sample_doc, "DRAFT", tile=True, rotate=0, font_size=12,
        )
        assert "DRAFT" in self._flat_text(sample_doc[0])


class TestRangeParsing:
    def test_parse_page_range(self):
        assert PDFEditor.parse_page_range("1-3", 10) == [0, 1, 2]
        assert PDFEditor.parse_page_range("1,3,5", 10) == [0, 2, 4]
        assert PDFEditor.parse_page_range("5-", 10) == [4, 5, 6, 7, 8, 9]
        assert PDFEditor.parse_page_range("-3", 10) == [0, 1, 2]
        assert PDFEditor.parse_page_range("all", 10) == list(range(10))
        assert PDFEditor.parse_page_range("7", 10) == [6]
        assert PDFEditor.parse_page_range("odd", 6) == [0, 2, 4]
        assert PDFEditor.parse_page_range("even", 6) == [1, 3, 5]

    def test_parse_page_range_rejects_reversed_range(self):
        with pytest.raises(ValueError, match="Invalid page range"):
            PDFEditor.parse_page_range("3-1", 10)

    def test_page_in_scope(self):
        assert PDFEditor._page_in_scope(0, 3) is True
        assert PDFEditor._page_in_scope(0, 3, page_range="1") is True
        assert PDFEditor._page_in_scope(2, 3, page_range="1-2") is False
        assert PDFEditor._page_in_scope(0, 3, odd_even="odd") is True
        assert PDFEditor._page_in_scope(1, 3, odd_even="even") is True
