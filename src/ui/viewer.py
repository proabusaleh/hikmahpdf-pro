"""PDF Viewer Component"""

import customtkinter as ctk
from PIL import Image, ImageTk
import fitz  # PyMuPDF


class PDFViewer(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent,
            fg_color=app.colors["bg_dark"],
            corner_radius=12,
        )
        self.app = app
        self.current_page = 0
        self.zoom_level = 1.0
        self._page_images = {}
        self._photo_ref = None
        self._build()
        self._bind_shortcuts()

    def _build(self):
        """Build the viewer layout."""
        # Navigation bar
        nav_frame = ctk.CTkFrame(
            self,
            fg_color=self.app.colors["bg_medium"],
            corner_radius=10,
            height=45,
        )
        nav_frame.pack(fill="x", padx=8, pady=(8, 4))
        nav_frame.pack_propagate(False)

        self.prev_btn = ctk.CTkButton(
            nav_frame,
            text="◀ Previous",
            command=self._prev_page,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            width=110,
            height=33,
        )
        self.prev_btn.pack(side="left", padx=8, pady=6)

        # Page input
        page_input_frame = ctk.CTkFrame(nav_frame, fg_color="transparent")
        page_input_frame.pack(side="left", padx=10)

        ctk.CTkLabel(
            page_input_frame,
            text="Page",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left", padx=(0, 5))

        self.page_entry = ctk.CTkEntry(
            page_input_frame,
            width=55,
            height=30,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            justify="center",
            corner_radius=6,
        )
        self.page_entry.pack(side="left")
        self.page_entry.bind("<Return>", self._on_page_entry)

        self.total_pages_label = ctk.CTkLabel(
            page_input_frame,
            text="/ 0",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_secondary"],
        )
        self.total_pages_label.pack(side="left", padx=5)

        self.next_btn = ctk.CTkButton(
            nav_frame,
            text="Next ▶",
            command=self._next_page,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            width=110,
            height=33,
        )
        self.next_btn.pack(side="left", padx=8, pady=6)

        # Fit width button
        fit_btn = ctk.CTkButton(
            nav_frame,
            text="⊞ Fit Width",
            command=self._fit_width,
            font=ctk.CTkFont(size=12),
            fg_color="transparent",
            hover_color=self.app.colors["bg_card"],
            text_color=self.app.colors["text_secondary"],
            width=90,
            height=30,
            corner_radius=6,
        )
        fit_btn.pack(side="right", padx=8)

        # Canvas area with scrolling
        self.canvas_frame = ctk.CTkFrame(
            self,
            fg_color=self.app.colors["bg_dark"],
            corner_radius=10,
        )
        self.canvas_frame.pack(fill="both", expand=True, padx=8, pady=(4, 8))

        # Use tkinter Canvas for proper image display
        import tkinter as tk

        self.canvas = tk.Canvas(
            self.canvas_frame,
            bg="#1a1a24",
            highlightthickness=0,
            relief="flat",
        )

        self.v_scrollbar = ctk.CTkScrollbar(
            self.canvas_frame,
            command=self.canvas.yview,
            button_color=self.app.colors["bg_light"],
            button_hover_color=self.app.colors["accent"],
        )
        self.h_scrollbar = ctk.CTkScrollbar(
            self.canvas_frame,
            command=self.canvas.xview,
            orientation="horizontal",
            button_color=self.app.colors["bg_light"],
            button_hover_color=self.app.colors["accent"],
        )

        self.canvas.configure(
            yscrollcommand=self.v_scrollbar.set,
            xscrollcommand=self.h_scrollbar.set,
        )

        self.v_scrollbar.pack(side="right", fill="y", padx=(0, 2), pady=2)
        self.h_scrollbar.pack(side="bottom", fill="x", padx=2, pady=(0, 2))
        self.canvas.pack(side="left", fill="both", expand=True, padx=2, pady=2)

        # Mouse wheel scrolling
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<Button-4>", self._on_mouse_wheel)
        self.canvas.bind("<Button-5>", self._on_mouse_wheel)

        # Welcome message
        self._show_welcome()

    def _bind_shortcuts(self):
        """Bind keyboard navigation shortcuts."""
        try:
            self.canvas.bind_all("<Home>", lambda e: self._first_page())
            self.canvas.bind_all("<End>", lambda e: self._last_page())
            self.canvas.bind_all("<Prior>", lambda e: self._prev_page())
            self.canvas.bind_all("<Next>", lambda e: self._next_page())
            self.canvas.bind_all("<Control-plus>", lambda e: self._zoom_in())
            self.canvas.bind_all("<Control-minus>", lambda e: self._zoom_out())
            self.canvas.bind_all("<Control-equal>", lambda e: self._zoom_in())
        except Exception:
            pass

    def _show_welcome(self):
        """Display welcome message on canvas."""
        self.canvas.delete("all")
        self.canvas.create_text(
            400,
            300,
            text="⚡ PDF Studio Pro",
            fill="#6c5ce7",
            font=("Segoe UI", 32, "bold"),
        )
        self.canvas.create_text(
            400,
            355,
            text="Open a PDF file to get started",
            fill="#a0a0b8",
            font=("Segoe UI", 14),
        )
        self.canvas.create_text(
            400,
            390,
            text="📂 File → Open  or  Ctrl+O",
            fill="#6c6c80",
            font=("Segoe UI", 12),
        )

    def load_document(self):
        """Load and display the current PDF document."""
        self._page_images.clear()
        self.current_page = 0
        total = self.app.pdf_manager.page_count
        self.total_pages_label.configure(text=f"/ {total}")
        self._render_page()

    def _render_page(self):
        """Render the current page to the canvas."""
        if not self.app.pdf_manager.is_loaded:
            return

        page_num = self.current_page
        zoom = self.zoom_level

        # Get page pixmap
        try:
            doc = self.app.pdf_manager.document
            page = doc[page_num]
            mat = fitz.Matrix(zoom * 2, zoom * 2)  # 2x for clarity
            pix = page.get_pixmap(matrix=mat, alpha=False)

            # Convert to PIL Image
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # Create PhotoImage
            self._photo_ref = ImageTk.PhotoImage(img)

            # Update canvas
            self.canvas.delete("all")
            canvas_width = self.canvas.winfo_width()
            x_offset = max(0, (canvas_width - img.width) // 2)

            self.canvas.create_image(
                x_offset + 10, 10, anchor="nw", image=self._photo_ref
            )
            self.canvas.configure(
                scrollregion=(
                    0,
                    0,
                    max(canvas_width, img.width + 20),
                    img.height + 20,
                )
            )

            # Update page entry
            self.page_entry.delete(0, "end")
            self.page_entry.insert(0, str(page_num + 1))
            self.app.update_page_info(
                page_num + 1, self.app.pdf_manager.page_count
            )
        except Exception as e:
            self.canvas.delete("all")
            self.canvas.create_text(
                400, 300, text=f"Error rendering page:\n{e}",
                fill="#e17055", font=("Segoe UI", 14),
            )

    def go_to_page(self, page_index: int):
        """Navigate to specific page."""
        if not self.app.pdf_manager.is_loaded:
            return
        total = self.app.pdf_manager.page_count
        self.current_page = max(0, min(page_index, total - 1))
        self._render_page()

    def set_zoom(self, zoom_level: float):
        """Set zoom level and re-render."""
        self.zoom_level = zoom_level
        if self.app.pdf_manager.is_loaded:
            self._render_page()

    def _prev_page(self):
        if self.current_page > 0:
            self.current_page -= 1
            self._render_page()

    def _next_page(self):
        if self.app.pdf_manager.is_loaded:
            if self.current_page < self.app.pdf_manager.page_count - 1:
                self.current_page += 1
                self._render_page()

    def _first_page(self):
        if self.app.pdf_manager.is_loaded:
            self.go_to_page(0)

    def _last_page(self):
        if self.app.pdf_manager.is_loaded:
            self.go_to_page(self.app.pdf_manager.page_count - 1)

    def _zoom_in(self):
        if self.app.pdf_manager.is_loaded:
            self.app.toolbar._zoom_in()

    def _zoom_out(self):
        if self.app.pdf_manager.is_loaded:
            self.app.toolbar._zoom_out()

    def _set_zoom_percent(self, percent: float):
        """Set zoom from toolbar (percent)."""
        if self.app.pdf_manager.is_loaded:
            self.zoom_level = percent / 100.0
            self.app.toolbar.zoom_slider.set(percent)
            self.app.toolbar.zoom_label.configure(text=f"{int(percent)}%")
            self._render_page()

    def _fit_page(self):
        """Fit entire page within the canvas view."""
        if not self.app.pdf_manager.is_loaded:
            return
        self.update_idletasks()
        cw = max(100, self.canvas.winfo_width() - 40)
        ch = max(100, self.canvas.winfo_height() - 40)
        page = self.app.pdf_manager.document[self.current_page]
        pw, ph = page.rect.width, page.rect.height
        new_zoom = min(cw / (pw * 2), ch / (ph * 2))
        self.zoom_level = new_zoom
        self.app.toolbar.zoom_slider.set(new_zoom * 100)
        self.app.toolbar.zoom_label.configure(text=f"{int(new_zoom * 100)}%")
        self._render_page()

    def _actual_size(self):
        """Set zoom to 100% (actual size)."""
        self._set_zoom_percent(100)

    def _on_page_entry(self, event):
        """Handle page number entry."""
        try:
            page_num = int(self.page_entry.get()) - 1
            self.go_to_page(page_num)
        except ValueError:
            pass

    def _fit_width(self):
        """Fit page to canvas width."""
        if not self.app.pdf_manager.is_loaded:
            return
        self.update_idletasks()
        canvas_width = self.canvas.winfo_width() - 40
        doc = self.app.pdf_manager.document
        page = doc[self.current_page]
        page_width = page.rect.width
        new_zoom = canvas_width / (page_width * 2)
        self.zoom_level = new_zoom
        self.app.toolbar.zoom_slider.set(new_zoom * 100)
        self.app.toolbar.zoom_label.configure(text=f"{int(new_zoom * 100)}%")
        self._render_page()

    def _on_mouse_wheel(self, event):
        """Handle mouse wheel scrolling."""
        if event.num == 4 or event.delta > 0:
            self.canvas.yview_scroll(-3, "units")
        elif event.num == 5 or event.delta < 0:
            self.canvas.yview_scroll(3, "units")