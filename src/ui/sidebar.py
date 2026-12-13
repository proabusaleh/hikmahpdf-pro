"""Sidebar Component - Tools & Page Thumbnails"""

import customtkinter as ctk
from tkinter import messagebox
from src.ui.dialogs import (
    MergeDialog,
    SplitDialog,
    WatermarkDialog,
    ConvertDialog,
    RotateDialog,
    ExtractPagesDialog,
    CompressDialog,
    PasswordDialog,
    ImageToPDFDialog,
    AddPageDialog,
    PageNumberDialog,
    ReorderDialog,
    DecryptDialog,
    AnnotateDialog,
    SignatureDialog,
    FindReplaceDialog,
    AddTextDialog,
    InsertImageDialog,
    ExtractImagesDialog,
    ImageWatermarkDialog,
    RedactDialog,
    BookmarksDialog,
    MetadataDialog,
    DocumentInfoDialog,
    FormsDialog,
    PagePropsDialog,
    PrintDialog,
    BatchDialog,
    ExtractTextDialog,
    CrossPDFSearchDialog,
    OCRDialog,
    CompareDialog,
)


class Sidebar(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent,
            fg_color=app.colors["bg_medium"],
            corner_radius=12,
            width=280,
        )
        self.app = app
        self.grid_propagate(False)
        self.pack_propagate(False)
        self._current_tab = "tools"
        self._build()

    def _build(self):
        """Build sidebar layout."""
        # Tab buttons
        tab_frame = ctk.CTkFrame(self, fg_color="transparent", height=40)
        tab_frame.pack(fill="x", padx=8, pady=(10, 5))
        tab_frame.pack_propagate(False)
        for col in range(3):
            tab_frame.grid_columnconfigure(col, weight=1, uniform="tab")

        self.tools_tab_btn = ctk.CTkButton(
            tab_frame,
            text="Tools",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=8,
            height=32,
            command=lambda: self._switch_tab("tools"),
        )
        self.tools_tab_btn.grid(
            row=0, column=0, sticky="ew", padx=(0, 3)
        )

        self.pages_tab_btn = ctk.CTkButton(
            tab_frame,
            text="Pages",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            corner_radius=8,
            height=32,
            command=lambda: self._switch_tab("pages"),
        )
        self.pages_tab_btn.grid(
            row=0, column=1, sticky="ew", padx=(3, 3)
        )

        self.bookmarks_tab_btn = ctk.CTkButton(
            tab_frame,
            text="Outline",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            corner_radius=8,
            height=32,
            command=lambda: self._switch_tab("bookmarks"),
        )
        self.bookmarks_tab_btn.grid(
            row=0, column=2, sticky="ew", padx=(3, 0)
        )

        # Separator
        sep = ctk.CTkFrame(
            self, fg_color=self.app.colors["border"], height=1
        )
        sep.pack(fill="x", padx=15, pady=5)

        # Content container
        self.content_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # Build all panels
        self._build_tools_panel()
        self._build_pages_panel()
        self._build_bookmarks_panel()

        # Show tools initially
        self.tools_panel.pack(fill="both", expand=True)

    def _switch_tab(self, tab_name):
        """Switch between tools, pages and bookmarks tabs."""
        self._current_tab = tab_name
        self.tools_panel.pack_forget()
        self.pages_panel.pack_forget()
        self.bookmarks_panel.pack_forget()

        for btn, tab in [
            (self.tools_tab_btn, "tools"),
            (self.pages_tab_btn, "pages"),
            (self.bookmarks_tab_btn, "bookmarks"),
        ]:
            active = tab == tab_name
            btn.configure(
                fg_color=(
                    self.app.colors["accent"]
                    if active
                    else self.app.colors["bg_light"]
                ),
                hover_color=(
                    self.app.colors["accent_hover"]
                    if active
                    else self.app.colors["bg_card"]
                ),
                text_color=(
                    "#ffffff"
                    if active
                    else self.app.colors["text_primary"]
                ),
            )

        if tab_name == "tools":
            self.tools_panel.pack(fill="both", expand=True)
        elif tab_name == "bookmarks":
            self.refresh_bookmarks()
            self.bookmarks_panel.pack(fill="both", expand=True)
        else:
            self.pages_panel.pack(fill="both", expand=True)

    def _build_tools_panel(self):
        """Build the tools panel."""
        self.tools_panel = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color="transparent",
            scrollbar_button_color=self.app.colors["bg_light"],
            scrollbar_button_hover_color=self.app.colors["accent"],
        )

        # Tool sections
        sections = [
            (
                "📝 Edit",
                [
                    ("✏️ Annotate Page", self._annotate),
                    ("✍️ Draw Signature", self._signature),
                    ("📝 Add Text", self._add_text),
                    ("🖼️ Insert Image", self._insert_image),
                    ("➕ Add Page", self._add_page),
                    ("🔄 Rotate Pages", self._rotate_pages),
                    ("📄 Extract Pages", self._extract_pages),
                    ("🗑️ Delete Page", self._delete_current_page),
                    ("📋 Duplicate Page", self._duplicate_page),
                    ("📏 Page Properties", self._page_properties),
                    ("🔎 Find & Replace", self._find_replace),
                ],
            ),
            (
                "📦 Organize",
                [
                    ("🔗 Merge PDFs", self._merge_pdfs),
                    ("✂️ Split PDF", self._split_pdf),
                    ("🔀 Reorder Pages", self._reorder_pages),
                ],
            ),
            (
                "🎨 Enhance",
                [
                    ("💧 Text Watermark", self._add_watermark),
                    ("🖼️ Image Watermark", self._image_watermark),
                    ("🔢 Page Numbers & Header", self._page_numbers),
                    ("📦 Compress", self._compress_pdf),
                    ("🗑️ Flatten Annotations", self._flatten_annotations),
                ],
            ),
            (
                "🔒 Security",
                [
                    ("🔒 Add Password", self._add_password),
                    ("🔓 Remove Password", self._remove_password),
                    ("🖍️ Redact Content", self._redact),
                ],
            ),
            (
                "🔄 Convert",
                [
                    ("📄 PDF → Images", self._convert_to_images),
                    ("🖼️ Images → PDF", self._images_to_pdf),
                    ("📖 Extract Text (Preview)", self._extract_text),
                    ("📝 PDF → Text", self._convert_to_text),
                    ("📘 PDF → Word", lambda: self._convert("pdf_to_docx")),
                    ("📗 PDF → Excel", lambda: self._convert("pdf_to_excel")),
                    ("🌐 PDF → HTML", lambda: self._convert("pdf_to_html")),
                    ("📄 PDF → Markdown", lambda: self._convert("pdf_to_markdown")),
                ],
            ),
            (
                "🗂️ Manage",
                [
                    ("📊 Document Info", self._doc_info),
                    ("🏷️ Metadata", self._metadata),
                    ("🔖 Bookmarks", self._bookmarks),
                    ("🗂️ Forms", self._forms),
                    ("🗃️ Extract Images", self._extract_images),
                    ("🗃️ Batch Process", self._batch),
                    ("🖨️ Print", self._print),
                    ("🔎 Search All PDFs", self._search_all),
                    ("🧠 OCR Current Page", self._ocr),
                    ("⇄ Compare PDFs", self._compare),
                ],
            ),
        ]

        for section_title, tools in sections:
            self._add_section(section_title, tools)

    def _build_bookmarks_panel(self):
        """Build the bookmarks quick-navigation panel."""
        self.bookmarks_panel = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color="transparent",
            scrollbar_button_color=self.app.colors["bg_light"],
            scrollbar_button_hover_color=self.app.colors["accent"],
        )

    def refresh_bookmarks(self):
        """Refresh the bookmark quick-nav list."""
        for widget in self.bookmarks_panel.winfo_children():
            widget.destroy()

        if not self.app.pdf_manager.is_loaded:
            ctk.CTkLabel(
                self.bookmarks_panel,
                text="Open a PDF to see bookmarks",
                font=ctk.CTkFont(size=12),
                text_color=self.app.colors["text_muted"],
            ).pack(pady=20)
            return

        from src.core.editor import PDFEditor
        toc = PDFEditor.get_bookmarks(self.app.pdf_manager.document)
        if not toc:
            ctk.CTkLabel(
                self.bookmarks_panel,
                text="No bookmarks found.\nAdd some in Tools → Bookmarks",
                font=ctk.CTkFont(size=12),
                text_color=self.app.colors["text_muted"],
            ).pack(pady=20)
            return

        for level, title, page in toc:
            btn = ctk.CTkButton(
                self.bookmarks_panel,
                text=f"{'  ' * (level - 1)}🔖 {title}  ({page})",
                font=ctk.CTkFont(size=12),
                fg_color=self.app.colors["bg_card"],
                hover_color=self.app.colors["accent"],
                text_color=self.app.colors["text_primary"],
                anchor="w",
                corner_radius=6,
                height=30,
                command=lambda p=page: self.app.viewer.go_to_page(p - 1),
            )
            btn.pack(fill="x", padx=5, pady=1)

    def _add_section(self, title: str, tools: list):
        """Add a tool section to the panel."""
        # Section header
        header = ctk.CTkLabel(
            self.tools_panel,
            text=title,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.app.colors["text_muted"],
            anchor="w",
        )
        header.pack(fill="x", padx=10, pady=(12, 4))

        # Tool buttons
        for text, command in tools:
            btn = ctk.CTkButton(
                self.tools_panel,
                text=text,
                command=command,
                font=ctk.CTkFont(size=13),
                fg_color=self.app.colors["bg_card"],
                hover_color=self.app.colors["accent"],
                text_color=self.app.colors["text_primary"],
                anchor="w",
                corner_radius=8,
                height=38,
            )
            btn.pack(fill="x", padx=8, pady=2)

    def _build_pages_panel(self):
        """Build the page thumbnails panel."""
        self.pages_panel = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color="transparent",
            scrollbar_button_color=self.app.colors["bg_light"],
            scrollbar_button_hover_color=self.app.colors["accent"],
        )
        self.page_buttons = []

    def refresh_pages(self):
        """Refresh page thumbnail list."""
        # Clear existing
        for widget in self.pages_panel.winfo_children():
            widget.destroy()
        self.page_buttons.clear()

        if not self.app.pdf_manager.is_loaded:
            return

        page_count = self.app.pdf_manager.page_count

        import fitz

        doc = self.app.pdf_manager.document
        for i in range(page_count):
            page_frame = ctk.CTkFrame(
                self.pages_panel,
                fg_color=self.app.colors["bg_card"],
                corner_radius=8,
            )
            page_frame.pack(fill="x", padx=5, pady=3)

            top = ctk.CTkFrame(page_frame, fg_color="transparent")
            top.pack(fill="x", padx=3, pady=(3, 0))

            btn = ctk.CTkButton(
                top,
                text=f"  📄 Page {i + 1}",
                font=ctk.CTkFont(size=13),
                fg_color="transparent",
                hover_color=self.app.colors["accent"],
                text_color=self.app.colors["text_primary"],
                anchor="w",
                corner_radius=6,
                height=32,
                command=lambda idx=i: self._go_to_page(idx),
            )
            btn.pack(fill="x", padx=0, pady=0)
            self.page_buttons.append(btn)

            move_row = ctk.CTkFrame(page_frame, fg_color="transparent")
            move_row.pack(fill="x", padx=3, pady=(0, 3))
            ctk.CTkButton(
                move_row,
                text="↑",
                width=35,
                height=24,
                command=lambda idx=i: self._move_page(idx, idx - 1),
            ).pack(side="left", padx=2)
            ctk.CTkButton(
                move_row,
                text="↓",
                width=35,
                height=24,
                command=lambda idx=i: self._move_page(idx, idx + 1),
            ).pack(side="left", padx=2)

            try:
                page = doc[i]
                mat = fitz.Matrix(0.2, 0.2)
                pix = page.get_pixmap(matrix=mat, alpha=False)
                from PIL import Image
                img = Image.frombytes(
                    "RGB", [pix.width, pix.height], pix.samples
                )
                img.thumbnail((240, 240))
                ctk_img = ctk.CTkImage(
                    light_image=img, dark_image=img,
                    size=(img.width, img.height),
                )
                label = ctk.CTkLabel(page_frame, text="", image=ctk_img)
                label.image = ctk_img
                label.pack(padx=5, pady=3)
            except Exception:
                pass

    def _go_to_page(self, page_index: int):
        """Navigate to specific page."""
        self.app.viewer.go_to_page(page_index)

    def _move_page(self, source, target):
        if target < 0 or target >= self.app.pdf_manager.page_count:
            return
        self.app.mark_dirty()
        document = self.app.pdf_manager.document
        document.move_page(source, target)
        self.app.viewer.load_document()
        self.refresh_pages()
        self.app.viewer.go_to_page(target)

    # --- Tool Actions ---
    def _check_loaded(self) -> bool:
        if not self.app.pdf_manager.is_loaded:
            messagebox.showwarning("Warning", "Please open a PDF first.")
            return False
        self.app.pdf_manager.mark_dirty()
        return True

    def _rotate_pages(self):
        if self._check_loaded():
            RotateDialog(self, self.app)

    def _add_page(self):
        if self._check_loaded():
            AddPageDialog(self, self.app)

    def _page_numbers(self):
        if self._check_loaded():
            PageNumberDialog(self, self.app)

    def _reorder_pages(self):
        if self._check_loaded():
            ReorderDialog(self, self.app)

    def _remove_password(self):
        if self._check_loaded():
            DecryptDialog(self, self.app)

    def _extract_pages(self):
        if self._check_loaded():
            ExtractPagesDialog(self, self.app)

    def _delete_current_page(self):
        if not self._check_loaded():
            return
        current = self.app.viewer.current_page
        total = self.app.pdf_manager.page_count
        if total <= 1:
            messagebox.showwarning("Warning", "Cannot delete the only page.")
            return
        confirm = messagebox.askyesno(
            "Delete Page", f"Delete page {current + 1}?"
        )
        if confirm:
            self.app.pdf_manager.delete_page(current)
            if self.app.viewer.current_page >= self.app.pdf_manager.page_count:
                self.app.viewer.current_page = self.app.pdf_manager.page_count - 1
            self.app.viewer.load_document()
            self.refresh_pages()
            self.app.set_status(f"Deleted page {current + 1}")

    def _duplicate_page(self):
        if not self._check_loaded():
            return
        current = self.app.viewer.current_page
        self.app.pdf_manager.duplicate_page(current)
        self.app.viewer.load_document()
        self.refresh_pages()
        self.app.set_status(f"Duplicated page {current + 1}")

    def _merge_pdfs(self):
        MergeDialog(self, self.app)

    def _split_pdf(self):
        if self._check_loaded():
            SplitDialog(self, self.app)

    def _add_watermark(self):
        if self._check_loaded():
            WatermarkDialog(self, self.app)

    def _compress_pdf(self):
        if self._check_loaded():
            CompressDialog(self, self.app)

    def _add_password(self):
        if self._check_loaded():
            PasswordDialog(self, self.app)

    def _convert_to_images(self):
        if self._check_loaded():
            ConvertDialog(self, self.app, mode="pdf_to_images")

    def _images_to_pdf(self):
        ImageToPDFDialog(self, self.app)

    def _extract_text(self):
        if self._check_loaded():
            ExtractTextDialog(self, self.app)

    def _convert_to_text(self):
        if self._check_loaded():
            ConvertDialog(self, self.app, mode="pdf_to_text")

    def _convert(self, mode):
        if self._check_loaded():
            ConvertDialog(self, self.app, mode=mode)

    def _annotate(self):
        if self._check_loaded():
            AnnotateDialog(self, self.app)

    def _signature(self):
        if self._check_loaded():
            SignatureDialog(self, self.app)

    def _add_text(self):
        if self._check_loaded():
            AddTextDialog(self, self.app)

    def _insert_image(self):
        if self._check_loaded():
            InsertImageDialog(self, self.app)

    def _find_replace(self):
        if self._check_loaded():
            FindReplaceDialog(self, self.app)

    def _page_properties(self):
        if self._check_loaded():
            PagePropsDialog(self, self.app)

    def _image_watermark(self):
        if self._check_loaded():
            ImageWatermarkDialog(self, self.app)

    def _redact(self):
        if self._check_loaded():
            RedactDialog(self, self.app)

    def _flatten_annotations(self):
        if not self._check_loaded():
            return
        from src.core.editor import PDFEditor
        confirm = messagebox.askyesno(
            "Flatten Annotations",
            "Bake all annotations into the page content?\n"
            "(Pages are re-rendered as images.)",
        )
        if confirm:
            PDFEditor.flatten_annotations(self.app.pdf_manager.document)
            self.app.viewer._render_page()
            self.app.set_status("Annotations flattened")

    def _bookmarks(self):
        if self._check_loaded():
            BookmarksDialog(self, self.app)

    def _metadata(self):
        if self._check_loaded():
            MetadataDialog(self, self.app)

    def _doc_info(self):
        if self._check_loaded():
            DocumentInfoDialog(self, self.app)

    def _forms(self):
        if self._check_loaded():
            FormsDialog(self, self.app)

    def _extract_images(self):
        if self._check_loaded():
            ExtractImagesDialog(self, self.app)

    def _batch(self):
        if self._check_loaded():
            BatchDialog(self, self.app)

    def _print(self):
        if self._check_loaded():
            PrintDialog(self, self.app)

    def _search_all(self):
        CrossPDFSearchDialog(self, self.app)

    def _ocr(self):
        if self._check_loaded():
            OCRDialog(self, self.app)

    def _compare(self):
        CompareDialog(self, self.app)