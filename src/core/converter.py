"""PDF Converter - Convert between PDF and other formats."""

import fitz  # PyMuPDF
import os
from typing import List
from PIL import Image


class PDFConverter:
    """Static methods for PDF conversion operations."""

    @staticmethod
    def pdf_to_images(
        document: fitz.Document,
        output_dir: str,
        image_format: str = "png",
        dpi: int = 150,
    ) -> int:
        """Convert PDF pages to images."""
        os.makedirs(output_dir, exist_ok=True)
        zoom = dpi / 72.0
        mat = fitz.Matrix(zoom, zoom)

        count = 0
        for i, page in enumerate(document):
            pix = page.get_pixmap(matrix=mat, alpha=False)

            if image_format == "jpeg":
                ext = "jpg"
            else:
                ext = image_format

            output_path = os.path.join(
                output_dir, f"page_{i + 1:04d}.{ext}"
            )

            if image_format == "jpeg":
                # Convert to PIL for JPEG (quality control)
                img = Image.frombytes(
                    "RGB", [pix.width, pix.height], pix.samples
                )
                img.save(output_path, "JPEG", quality=85)
            elif image_format == "tiff":
                img = Image.frombytes(
                    "RGB", [pix.width, pix.height], pix.samples
                )
                img.save(output_path, "TIFF")
            else:
                pix.save(output_path)

            count += 1

        return count

    @staticmethod
    def extract_text(
        document: fitz.Document,
        page_range: str = "",
        merge_split_words: bool = True,
        page_separators: bool = False,
    ) -> str:
        """High-fidelity full-text extraction preserving every character.

        Reconstructs text from span-level data (so nothing is dropped,
        including trailing periods), rejoins words split across lines,
        and keeps paragraph breaks. ``page_range`` accepts strings like
        '1-3, 5' (blank = all pages).
        """
        from src.core.editor import PDFEditor

        total = document.page_count
        if page_range.strip():
            indices = PDFEditor.parse_page_range(page_range.strip(), total)
        else:
            indices = list(range(total))

        pages = []
        for pno in indices:
            lines = []
            raw = document[pno].get_text("dict", sort=True)
            for block in raw["blocks"]:
                if block["type"] != 0:
                    continue  # skip image blocks
                for line in block["lines"]:
                    parts = []
                    prev_x1 = None
                    for span in line["spans"]:
                        text = span["text"]
                        if not text:
                            continue
                        x0 = span["bbox"][0]
                        if (
                            prev_x1 is not None
                            and (x0 - prev_x1) > 3.0
                            and not parts[-1].endswith(" ")
                        ):
                            parts.append(" ")
                        parts.append(text)
                        prev_x1 = span["bbox"][2]
                    lines.append("".join(parts).rstrip())

            if merge_split_words:
                lines = PDFConverter._merge_split_words(lines)

            page_text = "\n".join(lines)
            if page_separators:
                page_text = f"--- Page {pno + 1} ---\n{page_text}"
            pages.append(page_text)

        return "\n\n".join(pages)

    @staticmethod
    def _merge_split_words(lines: List[str]) -> List[str]:
        """Rejoin words that were split across lines (e.g. 'docume' + 'ntation.').

        Conservative: only merges when both fragments are long enough that a
        real continuation is likely, reducing false joins like 'text' + 'box'.
        """
        merged: List[str] = []
        for line in lines:
            if not line:
                merged.append(line)
                continue
            if merged and merged[-1]:
                prev = merged[-1]
                prev_last_word = prev.split()[-1] if prev.split() else ""
                nxt_first_word = line.split()[0] if line.split() else ""
                prev_end = prev[-1]
                nxt_start = line[0]

                # Words wrapped with a hyphen (e.g. 'inter-\nnational')
                hyphen_join = prev_end == "-"

                # Split-word continuation: both fragments are lowercase
                # letters and long enough that a real continuation is likely.
                stripped = nxt_first_word.strip(".,;:!?()'\"")
                frag_join = prev_end.islower() and nxt_start.islower()
                frag_join = frag_join and len(prev_last_word) >= 4
                frag_join = frag_join and len(stripped) >= 5

                if hyphen_join:
                    merged[-1] = prev[:-1] + line.lstrip()
                elif frag_join:
                    merged[-1] = prev + line.lstrip()
                else:
                    merged.append(line)
            else:
                merged.append(line)
        return merged

    @staticmethod
    def pdf_to_text(
        document: fitz.Document,
        output_path: str,
        page_range: str = "",
        merge_split_words: bool = True,
    ):
        """Extract text from all pages and save to a .txt file."""
        text_content = PDFConverter.extract_text(
            document,
            page_range=page_range,
            merge_split_words=merge_split_words,
            page_separators=True,
        )
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(text_content + "\n")

    @staticmethod
    def images_to_pdf(image_paths: List[str], output_path: str):
        """Convert multiple images to a single PDF."""
        doc = fitz.open()

        for img_path in image_paths:
            img = Image.open(img_path)
            # Convert to RGB if necessary
            if img.mode in ("RGBA", "P", "LA"):
                img = img.convert("RGB")

            # Save to temp bytes
            import io

            img_bytes = io.BytesIO()
            img.save(img_bytes, format="JPEG", quality=95)
            img_bytes.seek(0)

            # Create a page with image dimensions
            img_doc = fitz.open("jpg", img_bytes.read())
            pdf_bytes = img_doc.convert_to_pdf()
            img_pdf = fitz.open("pdf", pdf_bytes)
            doc.insert_pdf(img_pdf)

            img_doc.close()
            img_pdf.close()

        doc.save(output_path, garbage=4, deflate=True)
        doc.close()

    @staticmethod
    def pdf_to_docx(document: fitz.Document, output_path: str):
        """Convert PDF to DOCX (basic text extraction)."""
        try:
            from docx import Document as DocxDocument
            from docx.shared import Pt, Inches

            docx_doc = DocxDocument()

            for i, page in enumerate(document):
                if i > 0:
                    docx_doc.add_page_break()

                text = page.get_text("text")
                for paragraph in text.split("\n"):
                    if paragraph.strip():
                        p = docx_doc.add_paragraph(paragraph)
                        for run in p.runs:
                            run.font.size = Pt(11)

            docx_doc.save(output_path)
        except ImportError:
            raise ImportError(
                "python-docx is required for DOCX conversion. "
                "Install it with: pip install python-docx"
            )

    @staticmethod
    def pdf_to_excel(document: fitz.Document, output_path: str):
        """Convert PDF (text) to an Excel spreadsheet, best-effort table layout."""
        try:
            import openpyxl
        except ImportError:
            raise ImportError(
                "openpyxl is required for Excel conversion. "
                "Install it with: pip install openpyxl"
            )

        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        for pno, page in enumerate(document):
            ws = wb.create_sheet(title=f"Page {pno + 1}")
            # Group words into rows by y-coordinate
            words = sorted(page.get_text("words"), key=lambda w: (round(w[1], 0), w[0]))
            rows = {}
            for x0, y0, x1, y1, word, *_ in words:
                key = round(y0 / 8) * 8
                rows.setdefault(key, []).append((x0, word))
            for r, row in enumerate(rows.values(), 1):
                row.sort(key=lambda c: c[0])
                for c, (_, word) in enumerate(row, 1):
                    ws.cell(row=r, column=c, value=word)
            ws.column_dimensions["A"].width = 20
        wb.save(output_path)

    @staticmethod
    def pdf_to_html(document: fitz.Document, output_path: str):
        """Convert PDF to an HTML document (text + basic structure)."""
        parts = ["<!DOCTYPE html>", "<html><head><meta charset='utf-8'>",
                 "<title>PDF Export</title></head><body>"]
        for i, page in enumerate(document):
            parts.append(f"<h1 style='page-break-before:always;'>Page {i + 1}</h1>")
            html = page.get_text("html")
            parts.append(f"<div>{html}</div>")
        parts.append("</body></html>")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(parts))

    @staticmethod
    def pdf_to_markdown(document: fitz.Document, output_path: str):
        """Convert PDF to Markdown (per-page text)."""
        md = []
        for i, page in enumerate(document):
            text = page.get_text("text").strip()
            md.append(f"# Page {i + 1}\n\n{text}\n")
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n\n".join(md))

    @staticmethod
    def text_to_pdf(text: str, output_path: str, title: str = ""):
        """Create a PDF from plain text."""
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        margin = 72
        font = fitz.Font("helv")
        y = margin
        tw = fitz.TextWriter(page.rect)
        if title:
            tw.append(fitz.Point(margin, y), title, font=font, fontsize=20)
            y += 30
        for line in text.split("\n"):
            if y > 842 - margin:
                tw.write_text(page, color=(0, 0, 0), overlay=True)
                page = doc.new_page(width=595, height=842)
                tw = fitz.TextWriter(page.rect)
                y = margin
            tw.append(fitz.Point(margin, y), line, font=font, fontsize=12)
            y += 16
        tw.write_text(page, color=(0, 0, 0), overlay=True)
        doc.save(output_path, garbage=4, deflate=True)
        doc.close()

    @staticmethod
    def markdown_to_pdf(md_text: str, output_path: str):
        """Create a PDF from Markdown (headings + body text)."""
        doc = fitz.open()
        page = doc.new_page(width=595, height=842)
        margin = 72
        y = margin
        tw = fitz.TextWriter(page.rect)
        for line in md_text.split("\n"):
            stripped = line.strip()
            if stripped.startswith("#"):
                level = len(stripped) - len(stripped.lstrip("#"))
                text = stripped.lstrip("# ").strip()
                size = max(14, 26 - level * 3)
                if y > 842 - margin - 30:
                    tw.write_text(page, color=(0, 0, 0), overlay=True)
                    page = doc.new_page(width=595, height=842)
                    tw = fitz.TextWriter(page.rect)
                    y = margin
                tw.append(
                    fitz.Point(margin, y), text,
                    font=fitz.Font("hebo"), fontsize=size,
                )
                y += size + 10
            elif not stripped:
                y += 12
            else:
                if y > 842 - margin - 16:
                    tw.write_text(page, color=(0, 0, 0), overlay=True)
                    page = doc.new_page(width=595, height=842)
                    tw = fitz.TextWriter(page.rect)
                    y = margin
                tw.append(fitz.Point(margin, y), stripped, font=fitz.Font("helv"), fontsize=12)
                y += 16
        tw.write_text(page, color=(0, 0, 0), overlay=True)
        doc.save(output_path, garbage=4, deflate=True)
        doc.close()