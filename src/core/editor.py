"""PDF Editor - Page manipulation, watermarks, and more."""

import fitz  # PyMuPDF
import io
import os
import re
from typing import List, Optional, Tuple

from PIL import Image as PILImage


class PDFEditor:
    """Static methods for PDF editing operations."""

    @staticmethod
    def merge_pdfs(file_paths: List[str], output_path: str):
        """Merge multiple PDF files into one."""
        result = fitz.open()
        for path in file_paths:
            doc = fitz.open(path)
            result.insert_pdf(doc)
            doc.close()
        result.save(output_path, garbage=4, deflate=True)
        result.close()

    @staticmethod
    def split_pdf_single(document: fitz.Document, output_dir: str) -> int:
        """Split PDF into individual page files."""
        os.makedirs(output_dir, exist_ok=True)
        count = document.page_count
        for i in range(count):
            new_doc = fitz.open()
            new_doc.insert_pdf(document, from_page=i, to_page=i)
            output_path = os.path.join(output_dir, f"page_{i + 1:04d}.pdf")
            new_doc.save(output_path, garbage=4, deflate=True)
            new_doc.close()
        return count

    @staticmethod
    def split_pdf_at(
        document: fitz.Document, output_dir: str, split_page: int
    ):
        """Split PDF at a specific page number."""
        os.makedirs(output_dir, exist_ok=True)
        total = document.page_count

        if split_page < 1 or split_page >= total:
            raise ValueError(
                f"Split page must be between 1 and {total - 1}"
            )

        # Part 1: pages 1 to split_page
        part1 = fitz.open()
        part1.insert_pdf(document, from_page=0, to_page=split_page - 1)
        part1.save(
            os.path.join(output_dir, "part_1.pdf"), garbage=4, deflate=True
        )
        part1.close()

        # Part 2: pages split_page+1 to end
        part2 = fitz.open()
        part2.insert_pdf(document, from_page=split_page, to_page=total - 1)
        part2.save(
            os.path.join(output_dir, "part_2.pdf"), garbage=4, deflate=True
        )
        part2.close()

    @staticmethod
    def parse_page_range(range_str: str, total_pages: int) -> List[int]:
        """Parse a page range string into 0-based page indices.

        Supports '1-3', '5', '1,3,5', '5-' (to end), '-3' (from start),
        'all', 'odd', 'even' and combinations thereof.
        """
        pages = set()
        parts = range_str.replace(" ", "").split(",")

        for part in parts:
            if not part:
                continue
            part = part.lower()
            if part in ("", "all"):
                pages.update(range(total_pages))
            elif part == "odd":
                pages.update(range(0, total_pages, 2))
            elif part == "even":
                pages.update(range(1, total_pages, 2))
            elif part.startswith("-"):
                end = min(total_pages, int(part[1:]))
                pages.update(range(end))
            elif part.endswith("-"):
                start = max(1, int(part[:-1]))
                pages.update(range(start - 1, total_pages))
            elif "-" in part:
                start_text, end_text = part.split("-", 1)
                start = max(1, int(start_text))
                end = min(total_pages, int(end_text))
                if start > end:
                    raise ValueError(
                        f"Invalid page range: {part} (start must not exceed end)"
                    )
                pages.update(range(start - 1, end))
            else:
                p = int(part)
                if 1 <= p <= total_pages:
                    pages.add(p - 1)

        return sorted(pages)

    @staticmethod
    def extract_pages(
        document: fitz.Document, page_indices: List[int], output_path: str
    ):
        """Extract specific pages to a new PDF."""
        new_doc = fitz.open()
        for idx in page_indices:
            new_doc.insert_pdf(document, from_page=idx, to_page=idx)
        new_doc.save(output_path, garbage=4, deflate=True)
        new_doc.close()

    @staticmethod
    def _page_in_scope(
        page_index: int, total: int, page_range: str = "", odd_even: str = "all"
    ) -> bool:
        """Check whether a page matches a range string and odd/even filter."""
        if page_range.strip():
            indices = PDFEditor.parse_page_range(page_range.strip(), total)
            if page_index not in indices:
                return False
        if odd_even == "odd" and (page_index + 1) % 2 == 0:
            return False
        if odd_even == "even" and (page_index + 1) % 2 == 1:
            return False
        return True

    @staticmethod
    def add_watermark(
        document: fitz.Document,
        text: str,
        font_size: int = 50,
        opacity: float = 0.15,
        color_name: str = "gray",
        position: str = "center",
        rotate: float = 45,
        page_range: str = "",
        odd_even: str = "all",
        tile: bool = False,
        font: str = "helv",
    ):
        """Add a text watermark to pages (with position / tiling / scope)."""
        color_map = {
            "gray": (0.5, 0.5, 0.5),
            "red": (0.8, 0.1, 0.1),
            "blue": (0.1, 0.1, 0.8),
            "green": (0.1, 0.6, 0.2),
            "black": (0.0, 0.0, 0.0),
            "orange": (0.9, 0.5, 0.1),
        }
        color = color_map.get(color_name, (0.5, 0.5, 0.5))
        pos_map = {
            "top_left": (0.06, 0.06),
            "top_center": (0.5, 0.06),
            "top_right": (0.94, 0.06),
            "middle_left": (0.06, 0.5),
            "center": (0.5, 0.5),
            "middle_right": (0.94, 0.5),
            "bottom_left": (0.06, 0.94),
            "bottom_center": (0.5, 0.94),
            "bottom_right": (0.94, 0.94),
        }
        px, py = pos_map.get(position, (0.5, 0.5))
        fnt = fitz.Font(font)
        text_len = fnt.text_length(text, fontsize=font_size)

        for i, page in enumerate(document):
            if not PDFEditor._page_in_scope(i, document.page_count, page_range, odd_even):
                continue
            rect = page.rect

            if tile:
                tw = fitz.TextWriter(rect)
                step_x = text_len + font_size
                step_y = font_size * 3
                y = font_size
                while y < rect.height - font_size:
                    x = font_size
                    while x < rect.width - text_len:
                        tw.append(fitz.Point(x, y), text, font=fnt, fontsize=font_size)
                        x += step_x
                    y += step_y
                center = fitz.Point(
                    rect.x0 + rect.width / 2, rect.y0 + rect.height / 2
                )
                tw.write_text(
                    page, color=color, opacity=opacity, overlay=True,
                    morph=(center, fitz.Matrix(rotate, rotate)),
                )
            else:
                tw = fitz.TextWriter(rect)
                x = rect.width * px - text_len / 2
                y = rect.height * py
                tw.append(fitz.Point(x, y), text, font=fnt, fontsize=font_size)
                center = fitz.Point(rect.width * px, rect.height * py)
                tw.write_text(
                    page, color=color, opacity=opacity, overlay=True,
                    morph=(center, fitz.Matrix(rotate, rotate)),
                )

    @staticmethod
    def insert_image(
        document: fitz.Document,
        page_index: int,
        image_path: str,
        position: str = "center",
        scale: float = 0.4,
        opacity: float = 1.0,
        rotate: int = 0,
        flip_h: bool = False,
        flip_v: bool = False,
    ):
        """Insert an image on a page (scaled, positioned, styled)."""
        pos_map = {
            "top_left": (0.06, 0.06),
            "top_center": (0.5, 0.06),
            "top_right": (0.94, 0.06),
            "middle_left": (0.06, 0.5),
            "center": (0.5, 0.5),
            "middle_right": (0.94, 0.5),
            "bottom_left": (0.06, 0.94),
            "bottom_center": (0.5, 0.94),
            "bottom_right": (0.94, 0.94),
        }
        px, py = pos_map.get(position, (0.5, 0.5))
        img = PILImage.open(image_path).convert("RGBA")
        if flip_h:
            img = img.transpose(PILImage.FLIP_LEFT_RIGHT)
        if flip_v:
            img = img.transpose(PILImage.FLIP_TOP_BOTTOM)
        if rotate % 360 in (90, 180, 270):
            img = img.rotate(rotate % 360, expand=True)
        if opacity < 1.0:
            alpha = img.getchannel("A").point(lambda a: int(a * opacity))
            img.putalpha(alpha)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        stream = buf.getvalue()

        page = document[page_index]
        rect = page.rect
        iw = rect.width * scale
        ih = iw * img.height / img.width
        x0 = rect.width * px - iw / 2
        y0 = rect.height * py - ih / 2
        page.insert_image(
            fitz.Rect(x0, y0, x0 + iw, y0 + ih),
            stream=stream,
            overlay=True,
            keep_proportion=True,
        )
        return (x0, y0, x0 + iw, y0 + ih)

    @staticmethod
    def add_image_watermark(
        document: fitz.Document,
        image_path: str,
        opacity: float = 0.3,
        position: str = "center",
        scale: float = 0.3,
        tile: bool = False,
        page_range: str = "",
        odd_even: str = "all",
    ):
        """Overlay an image (logo) watermark on pages."""
        pos_map = {
            "top_left": (0.06, 0.06),
            "top_center": (0.5, 0.06),
            "top_right": (0.94, 0.06),
            "middle_left": (0.06, 0.5),
            "center": (0.5, 0.5),
            "middle_right": (0.94, 0.5),
            "bottom_left": (0.06, 0.94),
            "bottom_center": (0.5, 0.94),
            "bottom_right": (0.94, 0.94),
        }
        px, py = pos_map.get(position, (0.5, 0.5))

        # Pre-bake opacity into the image
        img = PILImage.open(image_path).convert("RGBA")
        img.thumbnail((1500, 1500))
        alpha = img.getchannel("A").point(lambda a: int(a * opacity))
        img.putalpha(alpha)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        stream = buf.getvalue()
        img_w, img_h = img.size

        for i, page in enumerate(document):
            if not PDFEditor._page_in_scope(i, document.page_count, page_range, odd_even):
                continue
            rect = page.rect
            iw = rect.width * scale
            ih = iw * img_h / img_w

            if tile:
                gap = 20
                y = gap
                while y < rect.height:
                    x = gap
                    while x < rect.width:
                        page.insert_image(
                            fitz.Rect(x, y, x + iw, y + ih),
                            stream=stream,
                            overlay=True,
                            keep_proportion=True,
                        )
                        x += iw + gap
                    y += ih + gap
            else:
                x0 = rect.width * px - iw / 2
                y0 = rect.height * py - ih / 2
                page.insert_image(
                    fitz.Rect(x0, y0, x0 + iw, y0 + ih),
                    stream=stream,
                    overlay=True,
                    keep_proportion=True,
                )

    @staticmethod
    def compress_pdf(
        document: fitz.Document, output_path: str, quality: str = "medium"
    ) -> Tuple[int, int]:
        """Compress PDF and return (original_size, new_size)."""
        # Get original size
        temp_path = output_path + ".tmp"
        document.save(temp_path)
        original_size = os.path.getsize(temp_path)
        os.remove(temp_path)

        # Compression settings based on quality
        if quality == "low":
            # Aggressive compression
            document.save(
                output_path,
                garbage=4,
                deflate=True,
                clean=True,
                deflate_images=True,
                deflate_fonts=True,
                linear=True,
            )
        elif quality == "high":
            document.save(
                output_path,
                garbage=3,
                deflate=True,
                clean=True,
            )
        else:  # medium
            document.save(
                output_path,
                garbage=4,
                deflate=True,
                clean=True,
                deflate_images=True,
                deflate_fonts=True,
            )

        new_size = os.path.getsize(output_path)
        return original_size, new_size

    @staticmethod
    def encrypt_pdf(
        document: fitz.Document,
        output_path: str,
        user_password: str,
        owner_password: str,
        aes_256: bool = True,
        allow_print: bool = True,
        allow_copy: bool = True,
        allow_edit: bool = True,
        allow_annotate: bool = True,
    ):
        """Encrypt PDF with password protection and configurable permissions."""
        perm = 0
        if allow_print:
            perm |= fitz.PDF_PERM_PRINT
        if allow_copy:
            perm |= fitz.PDF_PERM_COPY
        if allow_edit:
            perm |= fitz.PDF_PERM_MODIFY
        if allow_annotate:
            perm |= fitz.PDF_PERM_ANNOTATE
        if perm == 0:
            perm = 0

        encryption = (
            fitz.PDF_ENCRYPT_AES_256 if aes_256 else fitz.PDF_ENCRYPT_AES_128
        )
        document.save(
            output_path,
            encryption=encryption,
            user_pw=user_password,
            owner_pw=owner_password,
            permissions=perm,
            garbage=4,
            deflate=True,
        )

    @staticmethod
    def insert_blank_page(
        document: fitz.Document,
        page_index: int,
        count: int = 1,
        width: float = 595,
        height: float = 842,
    ):
        """Insert blank page(s) at the given position (A4 by default)."""
        if page_index < 0:
            raise IndexError(f"Page index {page_index} out of range")
        for _ in range(count):
            pno = min(page_index, document.page_count)
            document.new_page(pno=pno, width=width, height=height)
            page_index += 1

    @staticmethod
    def insert_pdf_pages(
        document: fitz.Document,
        source_path: str,
        page_index: int,
        page_range: str = "",
    ):
        """Insert pages from another PDF at a given position."""
        src = fitz.open(source_path)
        try:
            if page_range.strip():
                indices = PDFEditor.parse_page_range(
                    page_range.strip(), src.page_count
                )
                # Insert in reverse so earlier pages stay at the target position
                for idx in reversed(indices):
                    document.insert_pdf(src, from_page=idx, to_page=idx, start_at=page_index)
            else:
                document.insert_pdf(src, start_at=page_index)
        finally:
            src.close()

    @staticmethod
    def add_page_numbers(
        document: fitz.Document,
        start_number: int = 1,
        position: str = "bottom_center",
        font_size: int = 12,
        font: str = "helv",
        color: tuple = (0.2, 0.2, 0.2),
    ):
        """Add page numbers to every page."""
        positions = {
            "bottom_center": (0.5, 0.97),
            "bottom_left": (0.06, 0.97),
            "bottom_right": (0.94, 0.97),
            "top_center": (0.5, 0.04),
            "top_left": (0.06, 0.04),
            "top_right": (0.94, 0.04),
        }
        x_frac, y_frac = positions.get(position, (0.5, 0.97))
        fnt = fitz.Font(font)

        for i, page in enumerate(document):
            rect = page.rect
            num_text = str(start_number + i)
            text_width = fnt.text_length(num_text, fontsize=font_size)
            x = rect.width * x_frac - text_width / 2
            y = rect.height * y_frac
            page.insert_text(
                fitz.Point(x, y),
                num_text,
                fontsize=font_size,
                fontname=font,
                color=color,
            )

    @staticmethod
    def add_header_footer(
        document: fitz.Document,
        header: str = "",
        footer: str = "",
        font_size: int = 11,
        color: tuple = (0.3, 0.3, 0.3),
    ):
        """Add a header and/or footer line to every page."""
        fnt = fitz.Font("helv")

        for page in document:
            rect = page.rect
            tw = fitz.TextWriter(rect)
            if header:
                tw.append(
                    fitz.Point(
                        (rect.width - fnt.text_length(header, fontsize=font_size)) / 2,
                        28,
                    ),
                    header,
                    font=fnt,
                    fontsize=font_size,
                )
            if footer:
                tw.append(
                    fitz.Point(
                        (rect.width - fnt.text_length(footer, fontsize=font_size)) / 2,
                        rect.height - 18,
                    ),
                    footer,
                    font=fnt,
                    fontsize=font_size,
                )
            tw.write_text(page, color=color, overlay=True)

    @staticmethod
    def reorder_pages(document: fitz.Document, new_order: List[int]):
        """Reorder pages. new_order is a list of 0-indexed page numbers."""
        total = document.page_count
        if sorted(new_order) != list(range(total)):
            raise ValueError("New order must contain every page exactly once.")

        current = list(range(total))
        for i, target in enumerate(new_order):
            pos = current.index(target)
            if pos != i:
                document.move_page(pos, i)
                current.pop(pos)
                current.insert(i, target)

    @staticmethod
    def remove_password(
        source_path: str, output_path: str, password: str = ""
    ):
        """Open a (possibly protected) PDF and save it without encryption."""
        doc = fitz.open(source_path)
        try:
            if doc.needs_pass:
                if not password:
                    raise ValueError(
                        "This PDF is password protected. Please enter its password."
                    )
                if not doc.authenticate(password):
                    raise ValueError("Incorrect password.")
            doc.save(
                output_path,
                garbage=4,
                deflate=True,
                encryption=fitz.PDF_ENCRYPT_NONE,
            )
        finally:
            doc.close()

    # ---------------------------------------------------------------- pages

    @staticmethod
    def reverse_pages(document: fitz.Document):
        """Reverse the order of all pages in place."""
        PDFEditor.reorder_pages(
            document, list(range(document.page_count - 1, -1, -1))
        )

    @staticmethod
    def crop_pages(
        document: fitz.Document,
        left: float = 0,
        top: float = 0,
        right: float = 0,
        bottom: float = 0,
    ):
        """Crop page margins (in points)."""
        for page in document:
            r = page.rect
            page.set_cropbox(
                fitz.Rect(
                    r.x0 + left, r.y0 + top, r.x1 - right, r.y1 - bottom
                )
            )

    @staticmethod
    def resize_pages(
        document: fitz.Document, width: float, height: float
    ):
        """Change the physical page size (content stays anchored top-left)."""
        for page in document:
            page.set_mediabox(fitz.Rect(0, 0, width, height))
            page.set_cropbox(fitz.Rect(0, 0, width, height))

    @staticmethod
    def replace_page(
        document: fitz.Document,
        page_index: int,
        source_path: str,
        source_page: int = 0,
    ):
        """Replace a page's content with a page from another PDF."""
        src = fitz.open(source_path)
        try:
            sp = min(source_page, src.page_count - 1)
            document[page_index].show_pdf_page(
                document[page_index].rect, src, sp
            )
        finally:
            src.close()

    @staticmethod
    def split_pdf_ranges(
        document: fitz.Document, output_dir: str, ranges: List[Tuple[int, int]]
    ) -> int:
        """Split PDF into parts based on (start, end) 1-based inclusive ranges."""
        os.makedirs(output_dir, exist_ok=True)
        total = document.page_count
        for i, (start, end) in enumerate(ranges, 1):
            start = max(1, min(start, total))
            end = max(start, min(end, total))
            nd = fitz.open()
            nd.insert_pdf(document, from_page=start - 1, to_page=end - 1)
            nd.save(
                os.path.join(output_dir, f"part_{i:03d}.pdf"),
                garbage=4,
                deflate=True,
            )
            nd.close()
        return len(ranges)

    @staticmethod
    def split_pdf_by_size(
        document: fitz.Document, output_dir: str, max_mb: float
    ) -> int:
        """Split PDF into parts, each under the given size in MB."""
        os.makedirs(output_dir, exist_ok=True)
        total = document.page_count
        max_bytes = int(max_mb * 1024 * 1024)

        # Measure each single-page file size
        page_sizes = []
        for i in range(total):
            nd = fitz.open()
            nd.insert_pdf(document, from_page=i, to_page=i)
            tmp = os.path.join(output_dir, f".tmp_{i}.pdf")
            nd.save(tmp, garbage=4, deflate=True)
            page_sizes.append(os.path.getsize(tmp))
            nd.close()

        parts = []
        current = []
        current_size = 0
        for i, size in enumerate(page_sizes):
            if current and current_size + size > max_bytes:
                parts.append(current)
                current = []
                current_size = 0
            current.append(i)
            current_size += size
        if current:
            parts.append(current)

        # Write part files
        for j, pages in enumerate(parts, 1):
            nd = fitz.open()
            for p in pages:
                nd.insert_pdf(document, from_page=p, to_page=p)
            out = os.path.join(output_dir, f"part_{j:03d}.pdf")
            nd.save(out, garbage=4, deflate=True)
            nd.close()

        # Cleanup temp files
        for i in range(total):
            tmp = os.path.join(output_dir, f".tmp_{i}.pdf")
            if os.path.exists(tmp):
                os.remove(tmp)
        return len(parts)

    # ------------------------------------------------------------ redaction

    @staticmethod
    def redact_text(
        document: fitz.Document,
        patterns: List[str],
        fill_color: Tuple[float, float, float] = (0, 0, 0),
        mode: str = "blackout",
    ):
        """Permanently redact text matching keywords or regex patterns."""
        count = 0
        for page in document:
            matched = False
            for pattern in patterns:
                try:
                    rects = page.search_for(pattern)
                except Exception:
                    continue
                for r in rects:
                    page.add_redact_annot(
                        r,
                        fill=fill_color,
                        text="" if mode == "blackout" else None,
                    )
                    count += 1
                    matched = True
            if matched:
                page.apply_redactions()
        return count

    @staticmethod
    def redact_regex(
        document: fitz.Document,
        regex: str,
        fill_color: Tuple[float, float, float] = (0, 0, 0),
        mode: str = "blackout",
    ):
        """Redact text matching a regex across the whole document."""
        try:
            rx = re.compile(regex)
        except re.error as e:
            raise ValueError(f"Invalid regex: {e}")
        count = 0
        for page in document:
            words = page.get_text("words")
            matched = False
            for x0, y0, x1, y1, word, *_ in words:
                if rx.search(word):
                    page.add_redact_annot(
                        fitz.Rect(x0, y0, x1, y1),
                        fill=fill_color,
                        text="" if mode == "blackout" else None,
                    )
                    count += 1
                    matched = True
            if matched:
                page.apply_redactions()
        return count

    # ---------------------------------------------------------- annotations

    @staticmethod
    def add_annotation(
        document: fitz.Document,
        page_index: int,
        kind: str,
        text: str = "",
        color: Tuple[float, float, float] = (1.0, 0.85, 0.2),
        opacity: float = 1.0,
        points: Optional[List[Tuple[float, float]]] = None,
        stamp_index: int = 2,
    ):
        """Add an annotation of the given kind to a page."""
        page = document[page_index]
        rect = page.rect
        target = fitz.Rect(
            rect.x0 + rect.width * 0.15,
            rect.y0 + rect.height * 0.3,
            rect.x1 - rect.width * 0.15,
            rect.y1 - rect.height * 0.35,
        )
        annot = None

        if kind in ("highlight", "underline", "strikeout", "squiggly"):
            if text.strip():
                rects = page.search_for(text.strip())
                if not rects:
                    rects = [target]
            else:
                rects = [target]
            for r in rects:
                if kind == "highlight":
                    a = page.add_highlight_annot(r)
                elif kind == "underline":
                    a = page.add_underline_annot(r)
                elif kind == "strikeout":
                    a = page.add_strikeout_annot(r)
                else:
                    a = page.add_squiggly_annot(r)
                a.set_colors(stroke=color)
                a.set_opacity(opacity)
                a.update()
            return len(rects)

        if kind == "rect":
            annot = page.add_rect_annot(target)
        elif kind == "circle":
            annot = page.add_circle_annot(target)
        elif kind == "line":
            annot = page.add_line_annot(target.bl, target.tr)
        elif kind == "note":
            annot = page.add_text_annot(target.tl, text or "Note")
        elif kind == "stamp":
            stamps = [
                "Approved", "AsIs", "Confidential", "Departmental",
                "Draft", "Experimental", "Expired", "Final",
                "ForComment", "ForPublicRelease", "NotApproved",
                "NotForPublicRelease", "Sold", "TopSecret",
                "InitialHere", "SignHere", "Witness", "Certified",
            ]
            annot = page.add_stamp_annot(target, stamp=stamp_index)
        elif kind == "ink" and points:
            page.add_ink_annot([list(points)])
            return len(points)
        elif kind == "arrow":
            annot = page.add_line_annot(target.bl, target.tr)
            annot.set_colors(stroke=color)
            annot.set_opacity(opacity)
            annot.update()
            try:
                document.xref_set_key(
                    annot.xref, "LE", "[/OpenArrow /None]"
                )
            except Exception:
                pass
            return 1

        if annot is not None:
            annot.set_colors(stroke=color, fill=color)
            annot.set_opacity(opacity)
            annot.update()
            return 1
        return 0

    @staticmethod
    def clear_annotations(document: fitz.Document):
        """Remove all annotations from the document."""
        count = 0
        for page in document:
            for annot in list(page.annots() or []):
                page.delete_annot(annot)
                count += 1
        return count

    @staticmethod
    def flatten_annotations(document: fitz.Document):
        """Bake annotations into the page content (rasterizes pages)."""
        for page in document:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            stream = pix.tobytes("png")
            page.wrap_contents()
            for xref in page.get_contents():
                try:
                    document.update_stream(xref, b"")
                except Exception:
                    pass
            page.insert_image(page.rect, stream=stream, overlay=True)
            for annot in list(page.annots() or []):
                page.delete_annot(annot)

    # ------------------------------------------------------- text features

    @staticmethod
    def add_text(
        document: fitz.Document,
        page_index: int,
        x: float,
        y: float,
        text: str,
        fontsize: int = 14,
        fontname: str = "helv",
        color: Tuple[float, float, float] = (0, 0, 0),
    ):
        """Insert a text box at a given position on a page."""
        page = document[page_index]
        tw = fitz.TextWriter(page.rect)
        font = fitz.Font(fontname)
        line_y = y
        for line in str(text).split("\n"):
            tw.append(fitz.Point(x, line_y), line, font=font, fontsize=fontsize)
            line_y += fontsize * 1.4
        tw.write_text(page, color=color, overlay=True)

    @staticmethod
    def add_wrapped_text(
        document: fitz.Document,
        page_index: int,
        x: float,
        y: float,
        text: str,
        width: float,
        fontsize: int = 12,
        fontname: str = "helv",
        color: Tuple[float, float, float] = (0, 0, 0),
    ) -> int:
        """Insert text wrapped to a width and return the number of lines."""
        page = document[page_index]
        font = fitz.Font(fontname)
        words = str(text).split()
        lines = []
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if font.text_length(candidate, fontsize=fontsize) <= width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)

        tw = fitz.TextWriter(page.rect)
        line_y = y
        for line in lines:
            tw.append(fitz.Point(x, line_y), line, font=font, fontsize=fontsize)
            line_y += fontsize * 1.4
        tw.write_text(page, color=color, overlay=True)
        return len(lines)

    @staticmethod
    def highlight_matches(
        document: fitz.Document,
        text: str,
        color: Tuple[float, float, float] = (1, 0.9, 0.2),
        match_case: bool = False,
        whole_word: bool = False,
    ):
        """Highlight all matches of a text across the document."""
        if not text:
            return 0
        count = 0
        for page in document:
            rects = page.search_for(text, quads=False)
            for r in rects:
                snippet = page.get_textbox(r)
                if whole_word and snippet.strip() != text:
                    continue
                if match_case:
                    if text not in snippet:
                        continue
                elif text.lower() not in snippet.lower():
                    continue
                a = page.add_highlight_annot(r)
                a.set_colors(stroke=color)
                a.update()
                count += 1
        return count

    @staticmethod
    def clear_highlights(document: fitz.Document, text: str = ""):
        """Remove highlight annotations (optionally only for a given text)."""
        count = 0
        for page in document:
            for annot in list(page.annots() or []):
                if annot.type[0] == fitz.PDF_ANNOT_HIGHLIGHT:
                    if text:
                        matched = any(
                            annot.rect.intersects(r)
                            for r in page.search_for(text)
                        )
                        if not matched:
                            continue
                    page.delete_annot(annot)
                    count += 1
        return count

    @staticmethod
    def remove_annotations(
        document: fitz.Document,
        page_index: Optional[int] = None,
        annot_type: Optional[str] = None,
    ) -> int:
        """Remove annotations, optionally filtered by page and/or type."""
        if page_index is not None:
            pages = [document[page_index]]
        else:
            pages = list(document)
        count = 0
        for page in pages:
            for annot in list(page.annots() or []):
                if annot_type and annot.type[1] != annot_type:
                    continue
                page.delete_annot(annot)
                count += 1
        return count

    @staticmethod
    def remove_text(
        document: fitz.Document,
        text: str,
        page_index: Optional[int] = None,
    ) -> int:
        """Permanently remove (redact) all occurrences of the given text."""
        if not text.strip():
            return 0
        if page_index is not None:
            pages = [document[page_index]]
        else:
            pages = list(document)
        count = 0
        for page in pages:
            rects = page.search_for(text.strip())
            for r in rects:
                page.add_redact_annot(r, fill=(1, 1, 1), text="")
                count += 1
            if rects:
                page.apply_redactions()
        return count

    @staticmethod
    def remove_image(
        document: fitz.Document,
        page_index: int,
        rect: Tuple[float, float, float, float],
    ):
        """Erase an inserted image by redacting its area on the page."""
        page = document[page_index]
        page.add_redact_annot(fitz.Rect(*rect), fill=(1, 1, 1), text="")
        page.apply_redactions()

    @staticmethod
    def find_replace(
        document: fitz.Document,
        find: str,
        replace: str,
        match_case: bool = False,
        whole_word: bool = False,
    ):
        """Replace all occurrences of text (via redaction + re-insertion)."""
        if not find:
            return 0
        count = 0
        find_l = find if match_case else find.lower()
        for page in document:
            matches = []
            for x0, y0, x1, y1, word, *_ in page.get_text("words"):
                w = word if match_case else word.lower()
                ok = w == find_l if whole_word else find_l in w
                if ok:
                    matches.append(
                        (fitz.Rect(x0, y0, x1, y1), (x0, (y0 + y1) / 2))
                    )
            if not matches:
                continue
            for rect, _ in matches:
                page.add_redact_annot(rect, fill=(1, 1, 1), text="")
            page.apply_redactions()
            for _, (x, y) in matches:
                PDFEditor.add_text(
                    document, page.number, x, y, replace, fontsize=11
                )
            count += len(matches)
        return count

    @staticmethod
    def word_char_count(document: fitz.Document) -> Tuple[int, int]:
        """Return (word_count, char_count) across the document."""
        words = chars = 0
        for page in document:
            text = page.get_text("text")
            chars += len(text)
            words += len(text.split())
        return words, chars

    # ---------------------------------------------------------- bookmarks

    @staticmethod
    def get_bookmarks(document: fitz.Document) -> List[list]:
        """Return the document outline/bookmark tree."""
        return document.get_toc(simple=True)

    @staticmethod
    def set_bookmarks(document: fitz.Document, toc: List[list]):
        """Set the document outline from a TOC list."""
        document.set_toc(toc)

    @staticmethod
    def export_bookmarks(document: fitz.Document, output_path: str):
        """Export bookmarks to a text file (indented titles with pages)."""
        toc = document.get_toc(simple=True)
        with open(output_path, "w", encoding="utf-8") as f:
            for level, title, page in toc:
                indent = "  " * (level - 1)
                f.write(f"{indent}{title}\t{page}\n")

    @staticmethod
    def import_bookmarks(document: fitz.Document, input_path: str):
        """Import bookmarks from an exported text file."""
        toc = []
        with open(input_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line.strip():
                    continue
                spaces = len(line) - len(line.lstrip(" "))
                content = line.strip()
                if "\t" in content:
                    title, page = content.rsplit("\t", 1)
                else:
                    title, page = content, "1"
                toc.append([spaces // 2 + 1, title.strip(), int(page)])
        document.set_toc(toc)

    # ----------------------------------------------------------- metadata

    @staticmethod
    def update_metadata(document: fitz.Document, **fields):
        """Update document metadata fields (title, author, subject, keywords...)."""
        meta = dict(document.metadata)
        for k, v in fields.items():
            if k in meta:
                meta[k] = v
        document.set_metadata(meta)

    @staticmethod
    def strip_metadata(document: fitz.Document):
        """Remove all metadata for privacy."""
        document.set_metadata({})

    @staticmethod
    def to_grayscale(document: fitz.Document, output_path: str):
        """Save a grayscale (B&W) copy of the document."""
        new = fitz.open()
        for page in document:
            pix = page.get_pixmap(colorspace=fitz.csGRAY, alpha=False)
            p = new.new_page(width=page.rect.width, height=page.rect.height)
            p.insert_image(p.rect, stream=pix.tobytes("png"))
        new.save(output_path, garbage=4, deflate=True)
        new.close()

    @staticmethod
    def extract_images(
        document: fitz.Document,
        output_dir: str,
        image_format: str = "png",
        quality: int = 90,
    ) -> int:
        """Extract all embedded images to files."""
        os.makedirs(output_dir, exist_ok=True)
        count = 0
        seen = set()
        for pno in range(document.page_count):
            for img in document.get_page_images(pno, full=True):
                xref = img[0]
                if xref in seen:
                    continue
                seen.add(xref)
                try:
                    pix = fitz.Pixmap(document, xref)
                except Exception:
                    continue
                if pix.n - pix.alpha > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                ext = image_format.lower()
                if ext == "jpeg":
                    ext = "jpg"
                out = os.path.join(output_dir, f"image_{count + 1:04d}.{ext}")
                if ext == "jpg":
                    pil = PILImage.frombytes(
                        "RGB", [pix.width, pix.height], pix.samples
                    )
                    pil.save(out, "JPEG", quality=quality)
                else:
                    pix.save(out)
                count += 1
        return count

    # -------------------------------------------------------------- forms

    @staticmethod
    def add_form_field(
        document: fitz.Document,
        page_index: int,
        field_type: str,
        name: str,
        rect: Tuple[float, float, float, float],
        options: Optional[List[str]] = None,
        value: str = "",
        group: str = "",
    ):
        """Add a fillable form widget to a page."""
        page = document[page_index]
        w = fitz.Widget()
        w.field_name = name
        w.rect = fitz.Rect(*rect)
        w.field_value = value

        types = {
            "text": fitz.PDF_WIDGET_TYPE_TEXT,
            "checkbox": fitz.PDF_WIDGET_TYPE_CHECKBOX,
            "radio": fitz.PDF_WIDGET_TYPE_RADIOBUTTON,
            "combobox": fitz.PDF_WIDGET_TYPE_COMBOBOX,
            "listbox": fitz.PDF_WIDGET_TYPE_LISTBOX,
            "button": fitz.PDF_WIDGET_TYPE_BUTTON,
        }
        w.field_type = types.get(field_type, fitz.PDF_WIDGET_TYPE_TEXT)

        if field_type == "checkbox":
            w.check_style = 0  # 0 = check mark
            w.field_value = value or "Yes"
        elif field_type in ("combobox", "listbox"):
            w.choice_values = options or []
            w.field_value = value
        elif field_type == "radio":
            w.field_type = fitz.PDF_WIDGET_TYPE_RADIOBUTTON
            w.field_flags = fitz.PDF_BTN_FIELD_IS_RADIO
            w.button_caption = value or name
            w.field_value = value or "Yes"
        elif field_type == "button":
            w.field_value = value or "Submit"
        try:
            page.add_widget(w)
            return True
        except Exception:
            return False

    @staticmethod
    def list_form_fields(document: fitz.Document) -> List[dict]:
        """List all form fields (name, type, value, page)."""
        fields = []
        for pno in range(document.page_count):
            for widget in document[pno].widgets() or []:
                fields.append(
                    {
                        "page": pno + 1,
                        "name": widget.field_name or widget.name or "",
                        "type": widget.field_type_string or "text",
                        "value": widget.field_value or "",
                    }
                )
        return fields

    @staticmethod
    def fill_form(document: fitz.Document, data: dict) -> int:
        """Fill form fields from a {field_name: value} dict."""
        count = 0
        for page in document:
            for widget in page.widgets() or []:
                name = widget.field_name or widget.name
                if name in data:
                    widget.field_value = data[name]
                    widget.update()
                    count += 1
        return count

    @staticmethod
    def reset_form(document: fitz.Document):
        """Reset all form field values."""
        count = 0
        for page in document:
            for widget in page.widgets() or []:
                widget.field_value = ""
                widget.update()
                count += 1
        return count

    @staticmethod
    def flatten_forms(document: fitz.Document, output_path: str):
        """Flatten form fields (values baked in, fields removed)."""
        for page in document:
            page.clean_contents()
        document.save(output_path, garbage=4, deflate=True, clean=True)