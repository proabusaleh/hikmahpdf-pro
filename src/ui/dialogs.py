"""Dialog Windows for PDF Operations"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os
import threading

import fitz


class BaseDialog(ctk.CTkToplevel):
    """Base class for all dialogs."""

    def __init__(self, parent, app, title="Dialog", size="500x400"):
        super().__init__(parent)
        self.app = app
        self.title(title)
        self.geometry(size)
        self.resizable(False, False)
        self.configure(fg_color=app.colors["bg_dark"])
        self.transient(app)
        self.grab_set()

        # Center on screen
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (w // 2)
        y = (self.winfo_screenheight() // 2) - (h // 2)
        self.geometry(f"+{x}+{y}")

    def _make_header(self, text: str, emoji: str = ""):
        """Create a dialog header."""
        header = ctk.CTkLabel(
            self,
            text=f"{emoji} {text}",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.app.colors["accent_light"],
        )
        header.pack(padx=20, pady=(20, 10))

    def _make_separator(self):
        sep = ctk.CTkFrame(
            self, fg_color=self.app.colors["border"], height=1
        )
        sep.pack(fill="x", padx=20, pady=5)

    def _make_action_button(self, text, command, color=None):
        """Create a primary action button."""
        btn = ctk.CTkButton(
            self,
            text=text,
            command=command,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=color or self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=10,
            height=42,
        )
        btn.pack(fill="x", padx=30, pady=10)
        return btn


class MergeDialog(BaseDialog):
    """Dialog for merging multiple PDFs."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Merge PDFs", "550x500")
        self.file_list = []
        self._build()

    def _build(self):
        self._make_header("Merge PDF Files", "🔗")
        self._make_separator()

        # File list
        list_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        list_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.file_listbox = ctk.CTkTextbox(
            list_frame,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"],
            corner_radius=8,
            state="disabled",
        )
        self.file_listbox.pack(fill="both", expand=True, padx=10, pady=10)

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkButton(
            btn_frame,
            text="➕ Add Files",
            command=self._add_files,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            height=36,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(
            btn_frame,
            text="🗑️ Clear",
            command=self._clear_files,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b",
            corner_radius=8,
            height=36,
            width=100,
        ).pack(side="right", padx=(5, 0))

        self._make_action_button("🔗 Merge Files", self._merge)

    def _add_files(self):
        files = filedialog.askopenfilenames(
            title="Select PDFs to Merge",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if files:
            self.file_list.extend(files)
            self._refresh_list()

    def _clear_files(self):
        self.file_list.clear()
        self._refresh_list()

    def _refresh_list(self):
        self.file_listbox.configure(state="normal")
        self.file_listbox.delete("1.0", "end")
        for i, f in enumerate(self.file_list, 1):
            self.file_listbox.insert("end", f"{i}. {os.path.basename(f)}\n")
        self.file_listbox.configure(state="disabled")

    def _merge(self):
        if len(self.file_list) < 2:
            messagebox.showwarning("Warning", "Add at least 2 files to merge.")
            return

        output = filedialog.asksaveasfilename(
            title="Save Merged PDF",
            defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_merged.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if output:
            try:
                from src.core.editor import PDFEditor

                PDFEditor.merge_pdfs(self.file_list, output)
                self.app.set_status(f"Merged {len(self.file_list)} files → {os.path.basename(output)}")
                messagebox.showinfo("Success", "PDFs merged successfully!")
                self.destroy()
            except Exception as e:
                messagebox.showerror("Error", str(e))


class SplitDialog(BaseDialog):
    """Dialog for splitting PDF."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Split PDF", "460x430")
        self._build()

    def _build(self):
        self._make_header("Split PDF", "✂️")
        self._make_separator()

        total = self.app.pdf_manager.page_count
        info = ctk.CTkLabel(
            self,
            text=f"Document has {total} pages",
            font=ctk.CTkFont(size=13),
            text_color=self.app.colors["text_secondary"],
        )
        info.pack(pady=5)

        # Split mode
        mode_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        mode_frame.pack(fill="x", padx=20, pady=10)

        self.split_mode = ctk.StringVar(value="single")
        modes = [
            ("Each page as separate PDF", "single"),
            ("Split at specific page", "at_page"),
            ("Split by page ranges (e.g., 1-3; 4-6)", "ranges"),
            ("Split by max file size (MB)", "size"),
        ]
        for text, value in modes:
            ctk.CTkRadioButton(
                mode_frame,
                text=text,
                variable=self.split_mode,
                value=value,
                font=ctk.CTkFont(size=13),
                fg_color=self.app.colors["accent"],
                command=lambda: None,
            ).pack(padx=15, pady=2, anchor="w")

        entry_frame = ctk.CTkFrame(mode_frame, fg_color="transparent")
        entry_frame.pack(fill="x", padx=15, pady=(5, 10))

        self.param_label = ctk.CTkLabel(
            entry_frame,
            text="Split at page:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        )
        self.param_label.pack(side="left")

        self.split_param_entry = ctk.CTkEntry(
            entry_frame,
            width=140,
            height=30,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=6,
        )
        self.split_param_entry.pack(side="left", padx=10)
        self.split_param_entry.insert(0, "1")
        self.split_param_entry.bind(
            "<KeyRelease>", lambda e: self._update_param_label()
        )
        self._update_param_label()

        self._make_action_button("✂️ Split PDF", self._split)

    def _update_param_label(self):
        mode = self.split_mode.get()
        if mode == "at_page":
            self.param_label.configure(text="Split at page:")
        elif mode == "ranges":
            self.param_label.configure(text="Ranges (semicolon-separated):")
        elif mode == "size":
            self.param_label.configure(text="Max size per file (MB):")
        else:
            self.param_label.configure(text="")

    def _split(self):
        output_dir = filedialog.askdirectory(title="Select Output Folder")
        if not output_dir:
            return

        try:
            from src.core.editor import PDFEditor

            mode = self.split_mode.get()
            doc = self.app.pdf_manager.document
            if mode == "single":
                count = PDFEditor.split_pdf_single(doc, output_dir)
                self.app.set_status(f"Split into {count} files")
            elif mode == "at_page":
                page_num = int(self.split_param_entry.get())
                PDFEditor.split_pdf_at(doc, output_dir, page_num)
                self.app.set_status(f"Split at page {page_num}")
            elif mode == "ranges":
                parts = [
                    p.strip() for p in self.split_param_entry.get().split(";")
                    if p.strip()
                ]
                ranges = []
                for part in parts:
                    if "-" in part:
                        a, b = part.split("-", 1)
                        ranges.append((int(a), int(b)))
                    else:
                        p = int(part)
                        ranges.append((p, p))
                count = PDFEditor.split_pdf_ranges(doc, output_dir, ranges)
                self.app.set_status(f"Split into {count} parts")
            elif mode == "size":
                max_mb = float(self.split_param_entry.get())
                count = PDFEditor.split_pdf_by_size(doc, output_dir, max_mb)
                self.app.set_status(f"Split into {count} parts by size")

            messagebox.showinfo("Success", "PDF split successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class RotateDialog(BaseDialog):
    """Dialog for rotating pages."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Rotate Pages", "400x350")
        self._build()

    def _build(self):
        self._make_header("Rotate Pages", "🔄")
        self._make_separator()

        total = self.app.pdf_manager.page_count
        current = self.app.viewer.current_page + 1

        # Page selection
        page_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        page_frame.pack(fill="x", padx=20, pady=10)

        self.page_mode = ctk.StringVar(value="current")

        ctk.CTkRadioButton(
            page_frame,
            text=f"Current page ({current})",
            variable=self.page_mode,
            value="current",
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        ctk.CTkRadioButton(
            page_frame,
            text="All pages",
            variable=self.page_mode,
            value="all",
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=(5, 10), anchor="w")

        # Rotation angle
        angle_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        angle_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            angle_frame,
            text="Rotation Angle:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.angle_var = ctk.StringVar(value="90")
        angle_options = ctk.CTkSegmentedButton(
            angle_frame,
            values=["90", "180", "270"],
            variable=self.angle_var,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            selected_hover_color=self.app.colors["accent_hover"],
        )
        angle_options.pack(fill="x", padx=15, pady=(0, 10))

        self._make_action_button("🔄 Rotate", self._rotate)

    def _rotate(self):
        try:
            angle = int(self.angle_var.get())
            mode = self.page_mode.get()

            if mode == "current":
                page_idx = self.app.viewer.current_page
                self.app.pdf_manager.document[page_idx].set_rotation(
                    (self.app.pdf_manager.document[page_idx].rotation + angle) % 360
                )
            else:
                for page in self.app.pdf_manager.document:
                    page.set_rotation((page.rotation + angle) % 360)

            self.app.viewer._render_page()
            self.app.set_status(f"Rotated {'all pages' if mode == 'all' else 'current page'} by {angle}°")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ExtractPagesDialog(BaseDialog):
    """Dialog for extracting specific pages."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Extract Pages", "450x300")
        self._build()

    def _build(self):
        self._make_header("Extract Pages", "📄")
        self._make_separator()

        total = self.app.pdf_manager.page_count

        ctk.CTkLabel(
            self,
            text=f"Document has {total} pages",
            font=ctk.CTkFont(size=13),
            text_color=self.app.colors["text_secondary"],
        ).pack(pady=5)

        # Page range input
        range_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        range_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            range_frame,
            text="Page Range (e.g., 1-3, 5, 7-9):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.range_entry = ctk.CTkEntry(
            range_frame,
            font=ctk.CTkFont(size=14),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=38,
            placeholder_text="e.g., 1-3, 5, 7-9",
        )
        self.range_entry.pack(fill="x", padx=15, pady=(0, 10))

        self._make_action_button("📄 Extract Pages", self._extract)

    def _extract(self):
        range_text = self.range_entry.get().strip()
        if not range_text:
            messagebox.showwarning("Warning", "Please enter a page range.")
            return

        output = filedialog.asksaveasfilename(
            title="Save Extracted Pages",
            defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_extracted.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not output:
            return

        try:
            from src.core.editor import PDFEditor

            pages = PDFEditor.parse_page_range(
                range_text, self.app.pdf_manager.page_count
            )
            PDFEditor.extract_pages(
                self.app.pdf_manager.document, pages, output
            )
            self.app.set_status(f"Extracted {len(pages)} pages")
            messagebox.showinfo("Success", "Pages extracted successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class WatermarkDialog(BaseDialog):
    """Dialog for adding watermark."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Add Watermark", "450x450")
        self._build()

    def _build(self):
        self._make_header("Add Watermark", "💧")
        self._make_separator()

        # Watermark text
        text_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        text_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            text_frame,
            text="Watermark Text:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.wm_text_entry = ctk.CTkEntry(
            text_frame,
            font=ctk.CTkFont(size=14),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=38,
            placeholder_text="e.g., CONFIDENTIAL",
        )
        self.wm_text_entry.pack(fill="x", padx=15, pady=(0, 10))

        # Options
        options_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        options_frame.pack(fill="x", padx=20, pady=10)

        # Font size
        size_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        size_frame.pack(fill="x", padx=15, pady=(10, 5))

        ctk.CTkLabel(
            size_frame,
            text="Font Size:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")

        self.font_size_slider = ctk.CTkSlider(
            size_frame,
            from_=20,
            to=120,
            number_of_steps=20,
            width=150,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.font_size_slider.set(50)
        self.font_size_slider.pack(side="left", padx=10)

        self.size_label = ctk.CTkLabel(
            size_frame,
            text="50",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.app.colors["text_primary"],
            width=30,
        )
        self.size_label.pack(side="left")
        self.font_size_slider.configure(
            command=lambda v: self.size_label.configure(text=str(int(v)))
        )

        # Opacity
        opacity_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        opacity_frame.pack(fill="x", padx=15, pady=5)

        ctk.CTkLabel(
            opacity_frame,
            text="Opacity:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")

        self.opacity_slider = ctk.CTkSlider(
            opacity_frame,
            from_=0.05,
            to=0.5,
            number_of_steps=9,
            width=150,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.opacity_slider.set(0.15)
        self.opacity_slider.pack(side="left", padx=10)

        self.opacity_label = ctk.CTkLabel(
            opacity_frame,
            text="15%",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.app.colors["text_primary"],
            width=40,
        )
        self.opacity_label.pack(side="left")
        self.opacity_slider.configure(
            command=lambda v: self.opacity_label.configure(
                text=f"{int(v * 100)}%"
            )
        )

        # Color
        color_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        color_frame.pack(fill="x", padx=15, pady=(5, 10))

        ctk.CTkLabel(
            color_frame,
            text="Color:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")

        self.color_var = ctk.StringVar(value="gray")
        for color_name in ["gray", "red", "blue", "green", "black", "orange"]:
            ctk.CTkRadioButton(
                color_frame,
                text=color_name.capitalize(),
                variable=self.color_var,
                value=color_name,
                font=ctk.CTkFont(size=12),
                fg_color=self.app.colors["accent"],
            ).pack(side="left", padx=6)

        # Position + rotation
        pos_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        pos_frame.pack(fill="x", padx=15, pady=(5, 5))
        ctk.CTkLabel(
            pos_frame,
            text="Position:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.wm_pos_var = ctk.StringVar(value="center")
        positions = ["top_left", "top_center", "top_right", "middle_left",
                     "center", "middle_right", "bottom_left",
                     "bottom_center", "bottom_right"]
        ctk.CTkOptionMenu(
            pos_frame,
            values=positions,
            variable=self.wm_pos_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"],
            width=140,
        ).pack(side="left", padx=8)

        ctk.CTkLabel(
            pos_frame,
            text="Rotate:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left", padx=(10, 5))
        self.rotate_var = ctk.StringVar(value="45")
        ctk.CTkSegmentedButton(
            pos_frame,
            values=["0", "45", "90"],
            variable=self.rotate_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            width=180,
        ).pack(side="left")

        # Scope
        scope_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        scope_frame.pack(fill="x", padx=15, pady=(5, 5))
        ctk.CTkLabel(
            scope_frame,
            text="Pages:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.wm_scope_var = ctk.StringVar(value="All")
        scope_seg = ctk.CTkSegmentedButton(
            scope_frame,
            values=["All", "Odd", "Even", "Range"],
            variable=self.wm_scope_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            width=260,
        )
        scope_seg.pack(side="left", padx=8)
        self.wm_range_entry = ctk.CTkEntry(
            scope_frame,
            width=70,
            height=28,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            justify="center",
            placeholder_text="1-3",
        )
        self.wm_range_entry.pack(side="left", padx=5)

        self.tile_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            options_frame,
            text="Tile across page",
            variable=self.tile_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=(5, 10), anchor="w")

        self._make_action_button("💧 Apply Watermark", self._apply)

    def _apply(self):
        text = self.wm_text_entry.get().strip()
        if not text:
            messagebox.showwarning("Warning", "Please enter watermark text.")
            return

        try:
            from src.core.editor import PDFEditor

            font_size = int(self.font_size_slider.get())
            opacity = self.opacity_slider.get()
            color = self.color_var.get()

            scope = self.wm_scope_var.get()
            odd_even = "all"
            page_range = ""
            if scope == "Odd":
                odd_even = "odd"
            elif scope == "Even":
                odd_even = "even"
            elif scope == "Range":
                page_range = self.wm_range_entry.get()

            PDFEditor.add_watermark(
                self.app.pdf_manager.document,
                text, font_size, opacity, color,
                position=self.wm_pos_var.get(),
                rotate=float(self.rotate_var.get()),
                page_range=page_range,
                odd_even=odd_even,
                tile=self.tile_var.get(),
            )
            self.app.viewer._render_page()
            self.app.set_status(f"Watermark applied: '{text}'")
            messagebox.showinfo("Success", "Watermark added successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class CompressDialog(BaseDialog):
    """Dialog for compressing PDF."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Compress PDF", "420x320")
        self._build()

    def _build(self):
        self._make_header("Compress PDF", "📦")
        self._make_separator()

        # Compression level
        level_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        level_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            level_frame,
            text="Compression Quality:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.quality_var = ctk.StringVar(value="medium")
        qualities = [
            ("High Quality (larger file)", "high"),
            ("Medium Quality (balanced)", "medium"),
            ("Low Quality (smallest file)", "low"),
        ]

        for text, value in qualities:
            ctk.CTkRadioButton(
                level_frame,
                text=text,
                variable=self.quality_var,
                value=value,
                font=ctk.CTkFont(size=13),
                fg_color=self.app.colors["accent"],
            ).pack(padx=15, pady=4, anchor="w")

        # padding
        ctk.CTkFrame(level_frame, fg_color="transparent", height=5).pack()

        self._make_action_button("📦 Compress & Save", self._compress)

    def _compress(self):
        output = filedialog.asksaveasfilename(
            title="Save Compressed PDF",
            defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_compressed.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not output:
            return

        try:
            from src.core.editor import PDFEditor

            quality = self.quality_var.get()
            original_size, new_size = PDFEditor.compress_pdf(
                self.app.pdf_manager.document, output, quality
            )

            reduction = (1 - new_size / original_size) * 100 if original_size > 0 else 0
            self.app.set_status(
                f"Compressed: {original_size // 1024}KB → {new_size // 1024}KB ({reduction:.1f}% reduction)"
            )
            messagebox.showinfo(
                "Success",
                f"PDF compressed!\n\n"
                f"Original: {original_size // 1024} KB\n"
                f"Compressed: {new_size // 1024} KB\n"
                f"Reduction: {reduction:.1f}%",
            )
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class PasswordDialog(BaseDialog):
    """Dialog for adding password protection."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Password Protection", "420x350")
        self._build()

    def _build(self):
        self._make_header("Add Password", "🔒")
        self._make_separator()

        form_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form_frame.pack(fill="x", padx=20, pady=10)

        # User password
        ctk.CTkLabel(
            form_frame,
            text="User Password (to open):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.user_pw_entry = ctk.CTkEntry(
            form_frame,
            font=ctk.CTkFont(size=14),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=38,
            show="●",
            placeholder_text="Enter password",
        )
        self.user_pw_entry.pack(fill="x", padx=15, pady=(0, 10))

        # Owner password
        ctk.CTkLabel(
            form_frame,
            text="Owner Password (for editing):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(5, 5), anchor="w")

        self.owner_pw_entry = ctk.CTkEntry(
            form_frame,
            font=ctk.CTkFont(size=14),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=38,
            show="●",
            placeholder_text="Enter owner password (optional)",
        )
        self.owner_pw_entry.pack(fill="x", padx=15, pady=(0, 10))

        # Encryption level
        enc_row = ctk.CTkFrame(form_frame, fg_color="transparent")
        enc_row.pack(fill="x", padx=15, pady=(0, 5))
        ctk.CTkLabel(
            enc_row,
            text="Encryption:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.aes_var = ctk.StringVar(value="AES-256")
        ctk.CTkSegmentedButton(
            enc_row,
            values=["AES-128", "AES-256"],
            variable=self.aes_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            width=200,
        ).pack(side="left", padx=8)

        # Permissions
        ctk.CTkLabel(
            form_frame,
            text="Allowed Actions:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(5, 2), anchor="w")
        perm_row = ctk.CTkFrame(form_frame, fg_color="transparent")
        perm_row.pack(fill="x", padx=15, pady=(0, 10))
        self.allow_print = ctk.BooleanVar(value=True)
        self.allow_copy = ctk.BooleanVar(value=True)
        self.allow_edit = ctk.BooleanVar(value=True)
        self.allow_annotate = ctk.BooleanVar(value=True)
        for text, var in [
            ("Print", self.allow_print), ("Copy", self.allow_copy),
            ("Edit", self.allow_edit), ("Annotate", self.allow_annotate),
        ]:
            ctk.CTkCheckBox(
                perm_row,
                text=text,
                variable=var,
                font=ctk.CTkFont(size=12),
                fg_color=self.app.colors["accent"],
            ).pack(side="left", padx=8)

        self._make_action_button("🔒 Encrypt & Save", self._encrypt)

    def _encrypt(self):
        user_pw = self.user_pw_entry.get()
        owner_pw = self.owner_pw_entry.get() or user_pw

        if not user_pw:
            messagebox.showwarning("Warning", "Please enter a user password.")
            return

        output = filedialog.asksaveasfilename(
            title="Save Encrypted PDF",
            defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_encrypted.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not output:
            return

        try:
            from src.core.editor import PDFEditor

            PDFEditor.encrypt_pdf(
                self.app.pdf_manager.document, output, user_pw, owner_pw,
                aes_256=(self.aes_var.get() == "AES-256"),
                allow_print=self.allow_print.get(),
                allow_copy=self.allow_copy.get(),
                allow_edit=self.allow_edit.get(),
                allow_annotate=self.allow_annotate.get(),
            )
            self.app.set_status(f"Encrypted and saved: {os.path.basename(output)}")
            messagebox.showinfo("Success", "PDF encrypted successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


CONVERT_MODES = {
    "pdf_to_images": ("PDF → Images", "🖼️", ".pdf"),
    "pdf_to_text": ("PDF → Text", "📝", ".txt"),
    "pdf_to_docx": ("PDF → Word (.docx)", "📘", ".docx"),
    "pdf_to_excel": ("PDF → Excel (.xlsx)", "📗", ".xlsx"),
    "pdf_to_html": ("PDF → HTML", "🌐", ".html"),
    "pdf_to_markdown": ("PDF → Markdown", "📄", ".md"),
}


class ConvertDialog(BaseDialog):
    """Dialog for PDF conversion."""

    def __init__(self, parent, app, mode="pdf_to_images"):
        self.mode = mode
        title, emoji, ext = CONVERT_MODES.get(
            mode, ("PDF → Images", "🖼️", ".pdf")
        )
        self.ext = ext
        super().__init__(parent, app, title, "450x380")
        self._build()

    def _build(self):
        title, emoji, _ = CONVERT_MODES.get(
            self.mode, ("PDF → Images", "🖼️", ".pdf")
        )
        self._make_header(title, emoji)
        self._make_separator()

        total = self.app.pdf_manager.page_count
        ctk.CTkLabel(
            self,
            text=f"Convert {total} pages",
            font=ctk.CTkFont(size=13),
            text_color=self.app.colors["text_secondary"],
        ).pack(pady=5)

        if self.mode == "pdf_to_images":
            self._build_images_options()
            self._make_action_button("🖼️ Convert", self._convert_images)
        else:
            self._make_action_button("🔄 Convert & Save", self._convert_file)

    def _build_images_options(self):
        options_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        options_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            options_frame,
            text="Image Format:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.format_var = ctk.StringVar(value="PNG")
        ctk.CTkSegmentedButton(
            options_frame,
            values=["PNG", "JPEG", "TIFF"],
            variable=self.format_var,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
        ).pack(fill="x", padx=15, pady=5)

        dpi_frame = ctk.CTkFrame(options_frame, fg_color="transparent")
        dpi_frame.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            dpi_frame,
            text="DPI:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")

        self.dpi_var = ctk.StringVar(value="150")
        ctk.CTkSegmentedButton(
            dpi_frame,
            values=["72", "150", "300"],
            variable=self.dpi_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            width=200,
        ).pack(side="left", padx=10)

    def _convert_images(self):
        output_dir = filedialog.askdirectory(title="Select Output Folder")
        if not output_dir:
            return
        try:
            from src.core.converter import PDFConverter

            fmt = self.format_var.get().lower()
            dpi = int(self.dpi_var.get())
            count = PDFConverter.pdf_to_images(
                self.app.pdf_manager.document, output_dir, fmt, dpi
            )
            self.app.set_status(f"Exported {count} images to {output_dir}")
            messagebox.showinfo("Success", f"Exported {count} images!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _convert_file(self):
        filetypes = [
            ("All Files", "*.*"),
        ]
        suffix = {
            "pdf_to_text": "_text",
            "pdf_to_docx": "_word",
            "pdf_to_excel": "_excel",
            "pdf_to_html": "_html",
            "pdf_to_markdown": "_markdown",
        }.get(self.mode, "_converted")
        output = filedialog.asksaveasfilename(
            title="Save Converted File",
            defaultextension=self.ext,
            initialfile=f"{self.app.pdf_manager.base_name}{suffix}{self.ext}",
            filetypes=filetypes,
        )
        if not output:
            return
        try:
            from src.core.converter import PDFConverter

            doc = self.app.pdf_manager.document
            if self.mode == "pdf_to_text":
                PDFConverter.pdf_to_text(doc, output)
            elif self.mode == "pdf_to_docx":
                PDFConverter.pdf_to_docx(doc, output)
            elif self.mode == "pdf_to_excel":
                PDFConverter.pdf_to_excel(doc, output)
            elif self.mode == "pdf_to_html":
                PDFConverter.pdf_to_html(doc, output)
            elif self.mode == "pdf_to_markdown":
                PDFConverter.pdf_to_markdown(doc, output)
            self.app.set_status(f"Converted to {os.path.basename(output)}")
            messagebox.showinfo("Success", "Conversion complete!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ExtractTextDialog(BaseDialog):
    """Extract all text from the PDF with a live preview."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Extract Text", "640x700")
        self._preview_job = None
        self._build()

    def _build(self):
        self._make_header("Extract All Text", "📝")
        self._make_separator()

        # Options
        opts = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        opts.pack(fill="x", padx=20, pady=5)

        row1 = ctk.CTkFrame(opts, fg_color="transparent")
        row1.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(
            row1,
            text="Pages (blank = all):",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.range_entry = ctk.CTkEntry(
            row1,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=6,
            height=28,
            width=170,
            placeholder_text="e.g., 1-3, 5",
        )
        self.range_entry.pack(side="left", padx=10)
        self.range_entry.bind("<KeyRelease>", self._schedule_refresh)

        row2 = ctk.CTkFrame(opts, fg_color="transparent")
        row2.pack(fill="x", padx=15, pady=(5, 10))
        self.merge_var = ctk.BooleanVar(value=True)
        self.sep_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            row2,
            text="Rejoin split words (fix broken text)",
            variable=self.merge_var,
            command=self._schedule_refresh,
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_primary"],
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
        ).pack(side="left", padx=10)
        ctk.CTkCheckBox(
            row2,
            text="Page separators",
            variable=self.sep_var,
            command=self._schedule_refresh,
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_primary"],
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
        ).pack(side="left", padx=10)

        self.stats_var = ctk.StringVar(value="")
        ctk.CTkLabel(
            self,
            textvariable=self.stats_var,
            font=ctk.CTkFont(size=11),
            text_color=self.app.colors["text_muted"],
        ).pack(padx=20, pady=(2, 0), anchor="w")

        # Live preview
        preview_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        preview_frame.pack(fill="both", expand=True, padx=20, pady=8)
        self.preview = ctk.CTkTextbox(
            preview_frame,
            font=ctk.CTkFont(family="Consolas", size=12),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"],
            corner_radius=8,
            wrap="word",
            state="disabled",
        )
        self.preview.pack(fill="both", expand=True, padx=10, pady=10)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=(0, 10))
        ctk.CTkButton(
            btn_row,
            text="📋 Copy All",
            command=self._copy_all,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            height=38,
        ).pack(side="left", expand=True, fill="x", padx=(0, 5))
        ctk.CTkButton(
            btn_row,
            text="💾 Save to TXT...",
            command=self._save_txt,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=8,
            height=38,
        ).pack(side="left", expand=True, fill="x", padx=(5, 0))

        self._refresh_preview()

    def _schedule_refresh(self, *_):
        if self._preview_job:
            self.after_cancel(self._preview_job)
        self._preview_job = self.after(250, self._refresh_preview)

    def _refresh_preview(self):
        self._preview_job = None
        try:
            from src.core.converter import PDFConverter

            text = PDFConverter.extract_text(
                self.app.pdf_manager.document,
                page_range=self.range_entry.get(),
                merge_split_words=self.merge_var.get(),
                page_separators=self.sep_var.get(),
            )
        except Exception as e:
            text = f"Extraction error:\n{e}"
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.preview.configure(state="disabled")
        self.stats_var.set(
            f"📊 {len(text):,} characters · {len(text.split()):,} words"
        )

    def _copy_all(self):
        self.clipboard_clear()
        self.clipboard_append(self.preview.get("1.0", "end").strip())
        self.app.set_status("Extracted text copied to clipboard")

    def _save_txt(self):
        output = filedialog.asksaveasfilename(
            title="Save Extracted Text",
            defaultextension=".txt",
            initialfile=f"{self.app.pdf_manager.base_name}.txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
        )
        if not output:
            return
        try:
            from src.core.converter import PDFConverter

            text = PDFConverter.extract_text(
                self.app.pdf_manager.document,
                page_range=self.range_entry.get(),
                merge_split_words=self.merge_var.get(),
                page_separators=self.sep_var.get(),
            )
            with open(output, "w", encoding="utf-8") as f:
                f.write(text + "\n")
            self.app.set_status(f"Saved text to {os.path.basename(output)}")
            messagebox.showinfo("Success", f"Text saved to:\n{output}")
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ImageToPDFDialog(BaseDialog):
    """Dialog for converting images to PDF."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Images → PDF", "550x450")
        self.image_files = []
        self._build()

    def _build(self):
        self._make_header("Images to PDF", "🖼️")
        self._make_separator()

        # Image list
        list_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        list_frame.pack(fill="both", expand=True, padx=20, pady=10)

        self.file_listbox = ctk.CTkTextbox(
            list_frame,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"],
            corner_radius=8,
            state="disabled",
        )
        self.file_listbox.pack(fill="both", expand=True, padx=10, pady=10)

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkButton(
            btn_frame,
            text="➕ Add Images",
            command=self._add_images,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            height=36,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))

        ctk.CTkButton(
            btn_frame,
            text="🗑️ Clear",
            command=self._clear,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b",
            corner_radius=8,
            height=36,
            width=100,
        ).pack(side="right", padx=(5, 0))

        self._make_action_button("📄 Create PDF", self._create_pdf)

    def _add_images(self):
        files = filedialog.askopenfilenames(
            title="Select Images",
            filetypes=[
                ("Image Files", "*.png *.jpg *.jpeg *.bmp *.tiff *.gif"),
                ("All Files", "*.*"),
            ],
        )
        if files:
            self.image_files.extend(files)
            self._refresh_list()

    def _clear(self):
        self.image_files.clear()
        self._refresh_list()

    def _refresh_list(self):
        self.file_listbox.configure(state="normal")
        self.file_listbox.delete("1.0", "end")
        for i, f in enumerate(self.image_files, 1):
            self.file_listbox.insert("end", f"{i}. {os.path.basename(f)}\n")
        self.file_listbox.configure(state="disabled")

    def _create_pdf(self):
        if not self.image_files:
            messagebox.showwarning("Warning", "Please add at least one image.")
            return

        output = filedialog.asksaveasfilename(
            title="Save PDF",
            defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_images.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not output:
            return

        try:
            from src.core.converter import PDFConverter

            PDFConverter.images_to_pdf(self.image_files, output)
            self.app.set_status(
                f"Created PDF from {len(self.image_files)} images"
            )
            messagebox.showinfo("Success", "PDF created from images!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class AddPageDialog(BaseDialog):
    """Dialog for inserting blank pages or pages from another PDF."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Add Pages", "480x420")
        self._build()

    def _build(self):
        self._make_header("Add Pages", "➕")
        self._make_separator()

        # Mode selection
        mode_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        mode_frame.pack(fill="x", padx=20, pady=10)

        self.mode_var = ctk.StringVar(value="blank")
        ctk.CTkRadioButton(
            mode_frame,
            text="Insert blank page(s)",
            variable=self.mode_var,
            value="blank",
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["accent"],
            command=self._on_mode_change,
        ).pack(padx=15, pady=(10, 5), anchor="w")
        ctk.CTkRadioButton(
            mode_frame,
            text="Insert from another PDF",
            variable=self.mode_var,
            value="file",
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["accent"],
            command=self._on_mode_change,
        ).pack(padx=15, pady=(0, 10), anchor="w")

        # Blank page options
        self.blank_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        self.blank_frame.pack(fill="x", padx=20, pady=5)

        size_row = ctk.CTkFrame(self.blank_frame, fg_color="transparent")
        size_row.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(
            size_row,
            text="Page Size:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.size_var = ctk.StringVar(value="A4")
        size_seg = ctk.CTkSegmentedButton(
            size_row,
            values=["A4", "Letter", "Legal"],
            variable=self.size_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            width=260,
        )
        size_seg.pack(side="left", padx=10)

        count_row = ctk.CTkFrame(self.blank_frame, fg_color="transparent")
        count_row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            count_row,
            text="Number of Pages:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.count_entry = ctk.CTkEntry(
            count_row,
            width=60,
            height=30,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            justify="center",
            corner_radius=6,
        )
        self.count_entry.pack(side="left", padx=10)
        self.count_entry.insert(0, "1")

        # From-file options
        self.file_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        file_row = ctk.CTkFrame(self.file_frame, fg_color="transparent")
        file_row.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(
            file_row,
            text="Source PDF:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.file_path = ctk.CTkEntry(
            file_row,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=6,
            height=30,
        )
        self.file_path.pack(side="left", fill="x", expand=True, padx=5)
        ctk.CTkButton(
            file_row,
            text="Browse",
            command=self._browse_file,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=6,
            width=80,
            height=30,
        ).pack(side="left")

        range_row = ctk.CTkFrame(self.file_frame, fg_color="transparent")
        range_row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            range_row,
            text="Pages (blank = all):",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.range_entry = ctk.CTkEntry(
            range_row,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=6,
            height=30,
            placeholder_text="e.g., 1-3, 5",
        )
        self.range_entry.pack(side="left", padx=5)

        # Insert position
        pos_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        pos_frame.pack(fill="x", padx=20, pady=10)
        pos_row = ctk.CTkFrame(pos_frame, fg_color="transparent")
        pos_row.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(
            pos_row,
            text="Insert After Page:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.position_entry = ctk.CTkEntry(
            pos_row,
            width=60,
            height=30,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            justify="center",
            corner_radius=6,
        )
        self.position_entry.pack(side="left", padx=10)
        self.position_entry.insert(
            0, str(self.app.viewer.current_page + 1)
        )
        ctk.CTkLabel(
            pos_row,
            text="0 = beginning",
            font=ctk.CTkFont(size=11),
            text_color=self.app.colors["text_muted"],
        ).pack(side="left")

        self.file_frame.pack_forget()
        self._make_action_button("➕ Add Pages", self._add_pages)

    def _on_mode_change(self):
        if self.mode_var.get() == "blank":
            self.file_frame.pack_forget()
            self.blank_frame.pack(fill="x", padx=20, pady=5)
        else:
            self.blank_frame.pack_forget()
            self.file_frame.pack(fill="x", padx=20, pady=5)

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="Select PDF",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if path:
            self.file_path.delete(0, "end")
            self.file_path.insert(0, path)

    def _add_pages(self):
        try:
            from src.core.editor import PDFEditor

            position = int(self.position_entry.get())
            if position < 0:
                raise ValueError("Position must be 0 or greater.")
            page_index = min(position, self.app.pdf_manager.page_count)

            if self.mode_var.get() == "blank":
                count = max(1, int(self.count_entry.get()))
                sizes = {
                    "A4": (595, 842),
                    "Letter": (612, 792),
                    "Legal": (612, 1008),
                }
                w, h = sizes.get(self.size_var.get(), (595, 842))
                PDFEditor.insert_blank_page(
                    self.app.pdf_manager.document, page_index, count, w, h
                )
                self.app.set_status(f"Added {count} blank page(s)")
            else:
                src = self.file_path.get().strip()
                if not src or not os.path.exists(src):
                    raise ValueError("Please choose a source PDF file.")
                PDFEditor.insert_pdf_pages(
                    self.app.pdf_manager.document,
                    src,
                    page_index,
                    self.range_entry.get(),
                )
                self.app.set_status(
                    f"Inserted pages from {os.path.basename(src)}"
                )

            self.app.viewer.load_document()
            self.app.sidebar.refresh_pages()
            self.app.update_page_info(
                1, self.app.pdf_manager.page_count
            )
            messagebox.showinfo("Success", "Pages added successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class PageNumberDialog(BaseDialog):
    """Dialog for adding page numbers, header, and footer."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Page Numbers & Header/Footer", "460x480")
        self._build()

    def _build(self):
        self._make_header("Page Numbers & Header/Footer", "🔢")
        self._make_separator()

        # Page numbers
        num_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        num_frame.pack(fill="x", padx=20, pady=8)

        self.num_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            num_frame,
            text="Add page numbers",
            variable=self.num_var,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        row = ctk.CTkFrame(num_frame, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(0, 5))
        ctk.CTkLabel(
            row,
            text="Start At:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.start_entry = ctk.CTkEntry(
            row,
            width=60,
            height=30,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            justify="center",
            corner_radius=6,
        )
        self.start_entry.pack(side="left", padx=10)
        self.start_entry.insert(0, "1")

        ctk.CTkLabel(
            row,
            text="Position:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left", padx=(10, 5))
        self.pos_var = ctk.StringVar(value="bottom_center")
        pos_seg = ctk.CTkSegmentedButton(
            row,
            values=["Bottom Center", "Bottom Left", "Bottom Right", "Top Center"],
            variable=self.pos_var,
            font=ctk.CTkFont(size=11),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            width=360,
        )
        pos_seg.pack(side="left", padx=5)

        # Header
        head_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        head_frame.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(
            head_frame,
            text="Header Text (optional):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        self.header_entry = ctk.CTkEntry(
            head_frame,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=34,
            placeholder_text="e.g., Confidential Report",
        )
        self.header_entry.pack(fill="x", padx=15, pady=(0, 10))

        # Footer
        foot_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        foot_frame.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(
            foot_frame,
            text="Footer Text (optional):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        self.footer_entry = ctk.CTkEntry(
            foot_frame,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=34,
            placeholder_text="e.g., © 2026 Your Company",
        )
        self.footer_entry.pack(fill="x", padx=15, pady=(0, 10))

        # Font size
        size_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        size_frame.pack(fill="x", padx=20, pady=8)
        size_row = ctk.CTkFrame(size_frame, fg_color="transparent")
        size_row.pack(fill="x", padx=15, pady=10)
        ctk.CTkLabel(
            size_row,
            text="Font Size:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.font_size_slider = ctk.CTkSlider(
            size_row,
            from_=8,
            to=30,
            number_of_steps=22,
            width=200,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.font_size_slider.set(12)
        self.font_size_slider.pack(side="left", padx=10)
        self.size_label = ctk.CTkLabel(
            size_row,
            text="12",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.app.colors["text_primary"],
            width=30,
        )
        self.size_label.pack(side="left")
        self.font_size_slider.configure(
            command=lambda v: self.size_label.configure(text=str(int(v)))
        )

        self._make_action_button("🔢 Apply", self._apply)

    def _apply(self):
        try:
            from src.core.editor import PDFEditor

            doc = self.app.pdf_manager.document
            font_size = int(self.font_size_slider.get())

            if self.num_var.get():
                positions = {
                    "Bottom Center": "bottom_center",
                    "Bottom Left": "bottom_left",
                    "Bottom Right": "bottom_right",
                    "Top Center": "top_center",
                }
                PDFEditor.add_page_numbers(
                    doc,
                    start_number=int(self.start_entry.get()),
                    position=positions.get(self.pos_var.get(), "bottom_center"),
                    font_size=font_size,
                )

            header = self.header_entry.get().strip()
            footer = self.footer_entry.get().strip()
            if header or footer:
                PDFEditor.add_header_footer(doc, header, footer, font_size)

            self.app.viewer._render_page()
            self.app.set_status("Page numbers / header / footer applied")
            messagebox.showinfo("Success", "Applied successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ReorderDialog(BaseDialog):
    """Dialog for reordering pages."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Reorder Pages", "420x480")
        self._selected = None
        self.order = list(range(1, app.pdf_manager.page_count + 1))
        self._build()

    def _build(self):
        self._make_header("Reorder Pages", "🔀")
        self._make_separator()

        ctk.CTkLabel(
            self,
            text="Click a page to select it, then use the buttons to move it.",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(padx=20, pady=5)

        # Order list
        list_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        list_frame.pack(fill="both", expand=True, padx=20, pady=5)

        self.order_box = ctk.CTkTextbox(
            list_frame,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"],
            corner_radius=8,
        )
        self.order_box.pack(fill="both", expand=True, padx=10, pady=10)
        self.order_box.configure(state="disabled")
        self.order_box.bind("<Button-1>", self._on_click)

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkButton(
            btn_frame,
            text="⬆ Move Up",
            command=lambda: self._move(-1),
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            height=34,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            btn_frame,
            text="⬇ Move Down",
            command=lambda: self._move(1),
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            height=34,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        ctk.CTkButton(
            btn_frame,
            text="🔄 Reset",
            command=self._reset,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8,
            height=34,
            width=90,
        ).pack(side="left", padx=(4, 0))

        self._make_action_button("🔀 Apply New Order", self._apply)

    def _on_click(self, event):
        if not self.order:
            return
        index = self.order_box.index(f"@{event.x},{event.y}")
        line = int(index.split(".")[0])
        if 1 <= line <= len(self.order):
            self._selected = line - 1
            self._refresh_list()

    def _move(self, direction: int):
        if self._selected is None:
            messagebox.showinfo(
                "Reorder Pages", "Click a page in the list first."
            )
            return
        new_idx = self._selected + direction
        if new_idx < 0 or new_idx >= len(self.order):
            return
        self.order[self._selected], self.order[new_idx] = (
            self.order[new_idx],
            self.order[self._selected],
        )
        self._selected = new_idx
        self._refresh_list()

    def _reset(self):
        self.order = list(range(1, self.app.pdf_manager.page_count + 1))
        self._selected = None
        self._refresh_list()

    def _refresh_list(self):
        self.order_box.configure(state="normal")
        self.order_box.delete("1.0", "end")
        self.order_box.tag_configure(
            "selected", background=self.app.colors["accent"],
            foreground="#ffffff"
        )
        for i, page_num in enumerate(self.order):
            tag = "selected" if i == self._selected else None
            self.order_box.insert(
                "end", f"  📄 Page {page_num}\n", tag
            )
        self.order_box.configure(state="disabled")

    def _apply(self):
        try:
            from src.core.editor import PDFEditor

            new_order = [p - 1 for p in self.order]
            PDFEditor.reorder_pages(self.app.pdf_manager.document, new_order)
            self.app.viewer.load_document()
            self.app.sidebar.refresh_pages()
            self.app.set_status("Pages reordered")
            messagebox.showinfo("Success", "Pages reordered successfully!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class DecryptDialog(BaseDialog):
    """Dialog for removing password protection."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Remove Password", "420x300")
        self._build()

    def _build(self):
        self._make_header("Remove Password", "🔓")
        self._make_separator()

        info = ctk.CTkLabel(
            self,
            text="Removes password protection and saves an unlocked copy.",
            font=ctk.CTkFont(size=13),
            text_color=self.app.colors["text_secondary"],
        )
        info.pack(padx=20, pady=5)

        form_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form_frame.pack(fill="x", padx=20, pady=10)

        ctk.CTkLabel(
            form_frame,
            text="Password (required if protected):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")

        self.pw_entry = ctk.CTkEntry(
            form_frame,
            font=ctk.CTkFont(size=14),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=8,
            height=38,
            show="●",
            placeholder_text="Enter password",
        )
        self.pw_entry.pack(fill="x", padx=15, pady=(0, 10))

        self._make_action_button("🔓 Unlock & Save", self._decrypt)

    def _decrypt(self):
        from src.core.editor import PDFEditor

        source = self.app.pdf_manager.current_path
        if not source:
            messagebox.showwarning("Warning", "No PDF is currently open.")
            return

        output = filedialog.asksaveasfilename(
            title="Save Unlocked PDF",
            defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_unlocked.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not output:
            return

        try:
            PDFEditor.remove_password(source, output, self.pw_entry.get())
            self.app.set_status(f"Unlocked and saved: {os.path.basename(output)}")
            messagebox.showinfo("Success", "Password removed successfully!")
            self.destroy()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", str(e))


ANNOT_COLORS = {
    "Yellow": (1.0, 0.9, 0.2),
    "Green": (0.2, 0.9, 0.3),
    "Blue": (0.2, 0.6, 1.0),
    "Pink": (1.0, 0.4, 0.7),
    "Orange": (1.0, 0.6, 0.2),
    "Red": (1.0, 0.2, 0.2),
    "Black": (0.1, 0.1, 0.1),
    "White": (1.0, 1.0, 1.0),
}
COLOR_HEX = {
    "Yellow": "#ffe95e",
    "Green": "#66e86b",
    "Blue": "#66b3ff",
    "Pink": "#ff9ad5",
    "Orange": "#ffb34d",
    "Red": "#ff6666",
    "Black": "#222222",
    "White": "#ffffff",
}


class DrawPad(ctk.CTkFrame):
    """A simple freehand drawing canvas returning normalized points."""

    def __init__(self, parent, app, width=260, height=170, label="Draw here"):
        super().__init__(parent, fg_color=app.colors["bg_dark"], corner_radius=8)
        self.app = app
        self.points = []
        ctk.CTkLabel(
            self,
            text=label,
            font=ctk.CTkFont(size=11),
            text_color=app.colors["text_muted"],
        ).pack(pady=(6, 0))

        import tkinter as tk

        self.canvas = tk.Canvas(
            self, width=width, height=height,
            bg="white", highlightthickness=1,
            highlightbackground=app.colors["border"],
        )
        self.canvas.pack(padx=8, pady=8)
        self.canvas.bind("<Button-1>", self._start)
        self.canvas.bind("<B1-Motion>", self._canvas_draw)
        self.canvas.bind("<ButtonRelease-1>", self._end)

    def _start(self, event):
        self.points = [(event.x, event.y)]
        self.canvas.create_line(event.x, event.y, event.x + 1, event.y + 1,
                                fill="black", width=2, capstyle="round",
                                joinstyle="round")

    def _canvas_draw(self, event):
        if self.points:
            px, py = self.points[-1]
            self.canvas.create_line(px, py, event.x, event.y, fill="black",
                                    width=2, capstyle="round", joinstyle="round")
        self.points.append((event.x, event.y))

    def _end(self, event):
        pass

    def clear(self):
        self.canvas.delete("all")
        self.points = []

    def normalized_points(self):
        """Return points scaled to 0..1 relative to the canvas size."""
        if not self.points:
            return []
        w = self.canvas.winfo_width() or 1
        h = self.canvas.winfo_height() or 1
        return [(x / w, y / h) for x, y in self.points]


class AnnotateDialog(BaseDialog):
    """Dialog for adding annotations to the current page."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Annotate Page", "480x560")
        self._build()

    def _build(self):
        self._make_header("Annotate Page", "✏️")
        self._make_separator()

        # Annotation type
        type_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        type_frame.pack(fill="x", padx=20, pady=8)
        ctk.CTkLabel(
            type_frame,
            text="Annotation Type:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        self.kind_var = ctk.StringVar(value="highlight")
        kind_seg = ctk.CTkSegmentedButton(
            type_frame,
            values=["Highlight", "Underline", "Strikethrough", "Rect",
                    "Circle", "Line", "Arrow", "Note", "Stamp", "Ink"],
            variable=self.kind_var,
            font=ctk.CTkFont(size=11),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"],
            command=self._on_kind_change,
        )
        kind_seg.pack(fill="x", padx=15, pady=(0, 10))

        # Text input (for highlight/note/stamp)
        self.text_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        self.text_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            self.text_frame,
            text="Text (blank = center of page):",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        self.text_entry = ctk.CTkEntry(
            self.text_frame,
            font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"],
            corner_radius=6,
            height=32,
            placeholder_text="e.g., Important",
        )
        self.text_entry.pack(fill="x", padx=15, pady=(0, 10))

        # Stamp picker
        self.stamp_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        self.stamp_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            self.stamp_frame,
            text="Stamp:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        self.stamp_var = ctk.StringVar(value="Confidential")
        stamps = ["Approved", "AsIs", "Confidential", "Draft", "Final",
                  "Experimental", "Expired", "TopSecret", "NotApproved",
                  "SignHere", "InitialHere", "Certified"]
        ctk.CTkOptionMenu(
            self.stamp_frame,
            values=stamps,
            variable=self.stamp_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            button_hover_color=self.app.colors["accent_hover"],
            dropdown_fg_color=self.app.colors["bg_medium"],
        ).pack(fill="x", padx=15, pady=(0, 10))
        self.stamp_frame.pack_forget()

        # Draw pad (for ink)
        self.draw_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        self.draw_pad = DrawPad(self.draw_frame, self.app, label="Draw freehand")
        self.draw_pad.pack(padx=10, pady=10)
        ctk.CTkButton(
            self.draw_frame,
            text="🗑️ Clear Drawing",
            command=self.draw_pad.clear,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["danger"],
            height=28,
            corner_radius=6,
        ).pack(pady=(0, 10))

        # Color + opacity
        opt_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        opt_frame.pack(fill="x", padx=20, pady=5)
        self.color_var = ctk.StringVar(value="Yellow")
        color_row = ctk.CTkFrame(opt_frame, fg_color="transparent")
        color_row.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(
            color_row,
            text="Color:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        for name in ANNOT_COLORS:
            ctk.CTkButton(
                color_row,
                text="",
                width=26,
                height=26,
                fg_color=COLOR_HEX[name],
                hover_color=COLOR_HEX[name],
                corner_radius=13,
                command=lambda n=name: self.color_var.set(n),
            ).pack(side="left", padx=2)

        op_row = ctk.CTkFrame(opt_frame, fg_color="transparent")
        op_row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            op_row,
            text="Opacity:",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.opacity_slider = ctk.CTkSlider(
            op_row, from_=0.1, to=1.0, number_of_steps=9, width=150,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.opacity_slider.set(1.0)
        self.opacity_slider.pack(side="left", padx=10)
        self.opacity_label = ctk.CTkLabel(
            op_row, text="100%", font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.app.colors["text_primary"], width=40,
        )
        self.opacity_label.pack(side="left")
        self.opacity_slider.configure(
            command=lambda v: self.opacity_label.configure(text=f"{int(v * 100)}%")
        )

        self._make_action_button("✏️ Apply Annotation", self._apply)
        self._make_remove_button(
            "🗑️ Remove All Annotations", self._remove_all
        )

    def _make_remove_button(self, text, command):
        """Create a danger-styled remove action button."""
        ctk.CTkButton(
            self,
            text=text,
            command=command,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b",
            corner_radius=8,
            height=38,
        ).pack(fill="x", padx=30, pady=(0, 12))

    def _remove_all(self):
        from src.core.editor import PDFEditor

        confirm = messagebox.askyesno(
            "Remove Annotations",
            "Remove ALL annotations from the entire document?",
        )
        if not confirm:
            return
        count = PDFEditor.clear_annotations(self.app.pdf_manager.document)
        self.app.viewer._render_page()
        self.app.set_status(f"Removed {count} annotations")
        messagebox.showinfo("Success", f"Removed {count} annotations!")
        self.destroy()

    def _on_kind_change(self, kind):
        kind = self.kind_var.get()
        self.draw_frame.pack_forget()
        self.stamp_frame.pack_forget()
        if kind == "Ink":
            self.draw_frame.pack(fill="x", padx=20, pady=5)
        elif kind == "Stamp":
            self.stamp_frame.pack(fill="x", padx=20, pady=5)

    def _apply(self):
        try:
            from src.core.editor import PDFEditor

            kind = self.kind_var.get().lower()
            color = ANNOT_COLORS.get(self.color_var.get(), (1.0, 0.9, 0.2))
            opacity = self.opacity_slider.get()
            page_idx = self.app.viewer.current_page

            if kind == "ink":
                pts = self.draw_pad.normalized_points()
                if len(pts) < 2:
                    messagebox.showwarning(
                        "Warning", "Please draw something first."
                    )
                    return
                rect = self.app.pdf_manager.document[page_idx].rect
                page_pts = [
                    (rect.x0 + rect.width * x, rect.y0 + rect.height * y)
                    for x, y in pts
                ]
                PDFEditor.add_annotation(
                    self.app.pdf_manager.document, page_idx, "ink",
                    color=color, points=page_pts,
                )
            elif kind == "stamp":
                stamps = ["Approved", "AsIs", "Confidential", "Draft", "Final",
                          "Experimental", "Expired", "TopSecret", "NotApproved",
                          "SignHere", "InitialHere", "Certified"]
                idx = stamps.index(self.stamp_var.get())
                PDFEditor.add_annotation(
                    self.app.pdf_manager.document, page_idx, "stamp",
                    text=self.text_entry.get(), stamp_index=idx,
                )
            else:
                PDFEditor.add_annotation(
                    self.app.pdf_manager.document, page_idx, kind,
                    text=self.text_entry.get(), color=color, opacity=opacity,
                )

            self.app.viewer._render_page()
            self.app.set_status(f"Added {kind} annotation to page {page_idx + 1}")
            messagebox.showinfo("Success", "Annotation added!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class SignatureDialog(BaseDialog):
    """Draw and insert an ink signature."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Draw Signature", "400x360")
        self._build()

    def _build(self):
        self._make_header("Draw Signature", "✍️")
        self._make_separator()
        pad = DrawPad(self, self.app, width=320, height=180, label="Sign here")
        pad.pack(padx=20, pady=10)
        self.draw_pad = pad

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(
            btn_row, text="🗑️ Clear", command=pad.clear,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["danger"], corner_radius=8,
            height=36, width=100,
        ).pack(side="left", padx=(0, 5))
        ctk.CTkButton(
            btn_row, text="✍️ Insert Signature", command=self._apply,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"], corner_radius=8,
            height=36,
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))

        remove_btn = ctk.CTkButton(
            self,
            text="🗑️ Remove Signature(s) on This Page",
            command=self._remove_signature,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b",
            corner_radius=8,
            height=34,
        )
        remove_btn.pack(fill="x", padx=20, pady=(2, 12))

    def _remove_signature(self):
        from src.core.editor import PDFEditor

        confirm = messagebox.askyesno(
            "Remove Signature",
            "Remove all ink (signature) annotations on the current page?",
        )
        if not confirm:
            return
        count = PDFEditor.remove_annotations(
            self.app.pdf_manager.document,
            page_index=self.app.viewer.current_page,
            annot_type="Ink",
        )
        self.app.viewer._render_page()
        self.app.set_status(f"Removed {count} signature(s)")
        messagebox.showinfo("Success", f"Removed {count} signature(s)!")
        self.destroy()

    def _apply(self):
        pts = self.draw_pad.normalized_points()
        if len(pts) < 2:
            messagebox.showwarning("Warning", "Please draw a signature first.")
            return
        try:
            from src.core.editor import PDFEditor

            page = self.app.pdf_manager.document[self.app.viewer.current_page]
            rect = page.rect
            sig_w = rect.width * 0.35
            sig_h = rect.height * 0.1
            x0 = rect.x0 + rect.width * 0.1
            y0 = rect.y0 + rect.height * 0.78
            page_pts = [
                (x0 + x * sig_w, y0 + y * sig_h) for x, y in pts
            ]
            PDFEditor.add_annotation(
                self.app.pdf_manager.document,
                self.app.viewer.current_page,
                "ink", color=(0.1, 0.1, 0.1), points=page_pts,
            )
            self.app.viewer._render_page()
            self.app.set_status("Signature inserted")
            messagebox.showinfo("Success", "Signature inserted!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class FindReplaceDialog(BaseDialog):
    """Search, highlight, and replace text."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Find & Replace", "460x340")
        self._build()

    def _build(self):
        self._make_header("Find & Replace", "🔎")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        ctk.CTkLabel(
            form, text="Find:", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 3), anchor="w")
        self.find_entry = ctk.CTkEntry(
            form, font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=32,
        )
        self.find_entry.pack(fill="x", padx=15, pady=(0, 5))

        ctk.CTkLabel(
            form, text="Replace with:", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(5, 3), anchor="w")
        self.replace_entry = ctk.CTkEntry(
            form, font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=32,
        )
        self.replace_entry.pack(fill="x", padx=15, pady=(0, 5))

        opts = ctk.CTkFrame(form, fg_color="transparent")
        opts.pack(fill="x", padx=15, pady=(5, 10))
        self.match_case = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            opts, text="Match case", variable=self.match_case,
            font=ctk.CTkFont(size=12), fg_color=self.app.colors["accent"],
        ).pack(side="left", padx=(0, 15))
        self.whole_word = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            opts, text="Whole word", variable=self.whole_word,
            font=ctk.CTkFont(size=12), fg_color=self.app.colors["accent"],
        ).pack(side="left")

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(
            row, text="🔆 Highlight", command=self._highlight,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=36,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(
            row, text="🧹 Clear Highlights", command=self._clear_highlights,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=36,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        ctk.CTkButton(
            self, text="🔁 Replace All", command=self._replace,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b", corner_radius=10, height=42,
        ).pack(fill="x", padx=30, pady=10)

    def _highlight(self):
        text = self.find_entry.get()
        if not text:
            messagebox.showwarning("Warning", "Enter text to find.")
            return
        try:
            from src.core.editor import PDFEditor

            n = PDFEditor.highlight_matches(
                self.app.pdf_manager.document, text,
                match_case=self.match_case.get(),
                whole_word=self.whole_word.get(),
            )
            self.app.viewer._render_page()
            self.app.set_status(f"Highlighted {n} match(es)")
            messagebox.showinfo("Find", f"Found {n} match(es).")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _clear_highlights(self):
        from src.core.editor import PDFEditor
        n = PDFEditor.clear_highlights(self.app.pdf_manager.document)
        self.app.viewer._render_page()
        self.app.set_status(f"Cleared {n} highlight(s)")

    def _replace(self):
        find = self.find_entry.get()
        if not find:
            messagebox.showwarning("Warning", "Enter text to replace.")
            return
        confirm = messagebox.askyesno(
            "Replace All",
            f"Replace all '{find}' with '{self.replace_entry.get()}'?\n"
            "This cannot be undone easily.",
        )
        if not confirm:
            return
        try:
            from src.core.editor import PDFEditor

            n = PDFEditor.find_replace(
                self.app.pdf_manager.document, find,
                self.replace_entry.get(),
                match_case=self.match_case.get(),
                whole_word=self.whole_word.get(),
            )
            self.app.viewer._render_page()
            self.app.set_status(f"Replaced {n} occurrence(s)")
            messagebox.showinfo("Replace", f"Replaced {n} occurrence(s).")
        except Exception as e:
            messagebox.showerror("Error", str(e))


class AddTextDialog(BaseDialog):
    """Insert a text box on the current page."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Add Text", "460x420")
        self._build()

    def _build(self):
        self._make_header("Add Text", "📝")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        ctk.CTkLabel(
            form, text="Text:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        self.text_box = ctk.CTkTextbox(
            form, height=90, font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"], corner_radius=6,
        )
        self.text_box.pack(fill="x", padx=15, pady=(0, 10))

        # Font + size
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Font:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.font_var = ctk.StringVar(value="helv")
        ctk.CTkOptionMenu(
            row, values=["helv", "tiro", "couro", "hebo"],
            variable=self.font_var, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"], width=100,
        ).pack(side="left", padx=8)
        ctk.CTkLabel(
            row, text="Size:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left", padx=(10, 5))
        self.size_slider = ctk.CTkSlider(
            row, from_=8, to=48, number_of_steps=40, width=120,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.size_slider.set(14)
        self.size_slider.pack(side="left")

        pos_row = ctk.CTkFrame(form, fg_color="transparent")
        pos_row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            pos_row, text="X:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.x_entry = ctk.CTkEntry(
            pos_row, width=60, height=28, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], justify="center",
        )
        self.x_entry.insert(0, "72")
        self.x_entry.pack(side="left", padx=5)
        ctk.CTkLabel(
            pos_row, text="Y:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left", padx=(10, 5))
        self.y_entry = ctk.CTkEntry(
            pos_row, width=60, height=28, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], justify="center",
        )
        self.y_entry.insert(0, "72")
        self.y_entry.pack(side="left", padx=5)

        color_row = ctk.CTkFrame(form, fg_color="transparent")
        color_row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            color_row, text="Color:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.color_var = ctk.StringVar(value="Black")
        for name in ["Black", "Red", "Blue", "Green"]:
            ctk.CTkButton(
                color_row, text="", width=24, height=24,
                fg_color=COLOR_HEX[name], hover_color=COLOR_HEX[name],
                corner_radius=12,
                command=lambda n=name: self.color_var.set(n),
            ).pack(side="left", padx=3)

        self._make_action_button("📝 Insert Text", self._apply)
        ctk.CTkButton(
            self,
            text="🗑️ Remove This Text",
            command=self._remove_text,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b",
            corner_radius=8,
            height=38,
        ).pack(fill="x", padx=30, pady=(0, 12))

    def _remove_text(self):
        text = self.text_box.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Warning", "Enter the text to remove.")
            return
        confirm = messagebox.askyesno(
            "Remove Text",
            f"Permanently remove \"{text}\" from the document?\n"
            "(Matching text is redacted.)",
        )
        if not confirm:
            return
        try:
            from src.core.editor import PDFEditor

            count = PDFEditor.remove_text(
                self.app.pdf_manager.document, text
            )
            self.app.viewer._render_page()
            self.app.set_status(f"Removed {count} occurrence(s) of text")
            messagebox.showinfo("Success", f"Removed {count} occurrence(s)!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _apply(self):
        text = self.text_box.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Warning", "Enter some text.")
            return
        try:
            from src.core.editor import PDFEditor

            rgb = {
                "Black": (0, 0, 0), "Red": (0.8, 0.1, 0.1),
                "Blue": (0.1, 0.1, 0.8), "Green": (0.1, 0.6, 0.2),
            }
            PDFEditor.add_text(
                self.app.pdf_manager.document,
                self.app.viewer.current_page,
                float(self.x_entry.get()), float(self.y_entry.get()),
                text, fontsize=int(self.size_slider.get()),
                fontname=self.font_var.get(),
                color=rgb.get(self.color_var.get(), (0, 0, 0)),
            )
            self.app.viewer._render_page()
            self.app.set_status("Text inserted")
            messagebox.showinfo("Success", "Text inserted!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class InsertImageDialog(BaseDialog):
    """Insert an image on the current page."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Insert Image", "460x440")
        self._build()

    def _build(self):
        self._make_header("Insert Image", "🖼️")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        pick_row = ctk.CTkFrame(form, fg_color="transparent")
        pick_row.pack(fill="x", padx=15, pady=(10, 5))
        self.image_path = ctk.CTkEntry(
            pick_row, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=30,
        )
        self.image_path.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            pick_row, text="Browse", command=self._browse,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], width=80, height=30,
            corner_radius=6,
        ).pack(side="left")

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Size:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.scale_slider = ctk.CTkSlider(
            row, from_=0.1, to=1.0, number_of_steps=18, width=140,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.scale_slider.set(0.4)
        self.scale_slider.pack(side="left", padx=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Position:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.pos_var = ctk.StringVar(value="center")
        positions = ["top_left", "top_center", "top_right", "middle_left",
                     "center", "middle_right", "bottom_left",
                     "bottom_center", "bottom_right"]
        ctk.CTkOptionMenu(
            row, values=positions, variable=self.pos_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"], width=140,
        ).pack(side="left", padx=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Opacity:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.opacity_slider = ctk.CTkSlider(
            row, from_=0.1, to=1.0, number_of_steps=9, width=140,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.opacity_slider.set(1.0)
        self.opacity_slider.pack(side="left", padx=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            row, text="Rotate:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.rotate_var = ctk.StringVar(value="0")
        rot_seg = ctk.CTkSegmentedButton(
            row, values=["0", "90", "180", "270"], variable=self.rotate_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"], width=220,
        )
        rot_seg.pack(side="left", padx=8)
        self.flip_h = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            row, text="Flip H", variable=self.flip_h,
            font=ctk.CTkFont(size=12), fg_color=self.app.colors["accent"],
        ).pack(side="left", padx=5)
        self.flip_v = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            row, text="Flip V", variable=self.flip_v,
            font=ctk.CTkFont(size=12), fg_color=self.app.colors["accent"],
        ).pack(side="left", padx=5)

        self._make_action_button("🖼️ Insert Image", self._apply)
        ctk.CTkButton(
            self,
            text="🗑️ Remove Last Inserted Image",
            command=self._remove_image,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b",
            corner_radius=8,
            height=38,
        ).pack(fill="x", padx=30, pady=(0, 12))

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select Image",
            filetypes=[
                ("Image Files", "*.png *.jpg *.jpeg *.bmp *.gif *.webp"),
                ("All Files", "*.*"),
            ],
        )
        if path:
            self.image_path.delete(0, "end")
            self.image_path.insert(0, path)

    def _apply(self):
        path = self.image_path.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showwarning("Warning", "Please choose an image file.")
            return
        try:
            from src.core.editor import PDFEditor

            rect = PDFEditor.insert_image(
                self.app.pdf_manager.document,
                self.app.viewer.current_page, path,
                position=self.pos_var.get(),
                scale=self.scale_slider.get(),
                opacity=self.opacity_slider.get(),
                rotate=int(self.rotate_var.get()),
                flip_h=self.flip_h.get(),
                flip_v=self.flip_v.get(),
            )
            self._last_rect = rect
            self.app.viewer._render_page()
            self.app.set_status("Image inserted — you can remove it if needed")
            messagebox.showinfo(
                "Success", "Image inserted! Use the Remove button below "
                "to erase it if needed."
            )
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _remove_image(self):
        if not getattr(self, "_last_rect", None):
            messagebox.showwarning(
                "Warning", "Insert an image first, then you can remove it."
            )
            return
        confirm = messagebox.askyesno(
            "Remove Image",
            "Remove the image you just inserted?",
        )
        if not confirm:
            return
        try:
            from src.core.editor import PDFEditor

            PDFEditor.remove_image(
                self.app.pdf_manager.document,
                self.app.viewer.current_page,
                tuple(self._last_rect),
            )
            self._last_rect = None
            self.app.viewer._render_page()
            self.app.set_status("Image removed")
            messagebox.showinfo("Success", "Image removed!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ExtractImagesDialog(BaseDialog):
    """Extract all embedded images from the PDF."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Extract Images", "420x280")
        self._build()

    def _build(self):
        self._make_header("Extract All Images", "🗃️")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=10)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(
            row, text="Format:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.fmt_var = ctk.StringVar(value="png")
        ctk.CTkSegmentedButton(
            row, values=["png", "jpeg", "tiff"], variable=self.fmt_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"], width=220,
        ).pack(side="left", padx=10)

        self._make_action_button("🗃️ Extract & Save", self._extract)

    def _extract(self):
        output_dir = filedialog.askdirectory(title="Select Output Folder")
        if not output_dir:
            return
        try:
            from src.core.editor import PDFEditor

            n = PDFEditor.extract_images(
                self.app.pdf_manager.document, output_dir, self.fmt_var.get()
            )
            self.app.set_status(f"Extracted {n} image(s)")
            messagebox.showinfo("Success", f"Extracted {n} image(s)!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class ImageWatermarkDialog(BaseDialog):
    """Add an image watermark / logo overlay."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Image Watermark", "460x420")
        self._build()

    def _build(self):
        self._make_header("Image Watermark", "💧")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        pick_row = ctk.CTkFrame(form, fg_color="transparent")
        pick_row.pack(fill="x", padx=15, pady=(10, 5))
        self.image_path = ctk.CTkEntry(
            pick_row, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=30,
        )
        self.image_path.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            pick_row, text="Browse", command=self._browse,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], width=80, height=30,
            corner_radius=6,
        ).pack(side="left")

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Opacity:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.opacity_slider = ctk.CTkSlider(
            row, from_=0.05, to=1.0, number_of_steps=19, width=140,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.opacity_slider.set(0.3)
        self.opacity_slider.pack(side="left", padx=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Size:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.scale_slider = ctk.CTkSlider(
            row, from_=0.05, to=0.6, number_of_steps=22, width=140,
            button_color=self.app.colors["accent"],
            progress_color=self.app.colors["accent"],
        )
        self.scale_slider.set(0.3)
        self.scale_slider.pack(side="left", padx=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Position:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.pos_var = ctk.StringVar(value="center")
        positions = ["top_left", "top_center", "top_right", "middle_left",
                     "center", "middle_right", "bottom_left",
                     "bottom_center", "bottom_right"]
        ctk.CTkOptionMenu(
            row, values=positions, variable=self.pos_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"], width=140,
        ).pack(side="left", padx=8)

        self.tile_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            form, text="Tile across page", variable=self.tile_var,
            font=ctk.CTkFont(size=13), fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=5, anchor="w")

        scope_row = ctk.CTkFrame(form, fg_color="transparent")
        scope_row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            scope_row, text="Pages:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.scope_var = ctk.StringVar(value="all")
        scope_seg = ctk.CTkSegmentedButton(
            scope_row, values=["All", "Odd", "Even", "Range"],
            variable=self.scope_var, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"], width=260,
        )
        scope_seg.pack(side="left", padx=8)
        self.range_entry = ctk.CTkEntry(
            scope_row, width=70, height=28, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], justify="center",
            placeholder_text="1-3",
        )
        self.range_entry.pack(side="left", padx=5)

        self._make_action_button("💧 Apply Watermark", self._apply)

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select Watermark Image",
            filetypes=[("Image Files", "*.png *.jpg *.jpeg *.bmp *.gif"),
                       ("All Files", "*.*")],
        )
        if path:
            self.image_path.delete(0, "end")
            self.image_path.insert(0, path)

    def _apply(self):
        path = self.image_path.get().strip()
        if not path or not os.path.exists(path):
            messagebox.showwarning("Warning", "Please choose an image file.")
            return
        try:
            from src.core.editor import PDFEditor

            scope = self.scope_var.get()
            odd_even = "all"
            page_range = ""
            if scope == "Odd":
                odd_even = "odd"
            elif scope == "Even":
                odd_even = "even"
            elif scope == "Range":
                page_range = self.range_entry.get()

            PDFEditor.add_image_watermark(
                self.app.pdf_manager.document, path,
                opacity=self.opacity_slider.get(),
                position=self.pos_var.get(),
                scale=self.scale_slider.get(),
                tile=self.tile_var.get(),
                page_range=page_range,
                odd_even=odd_even,
            )
            self.app.viewer._render_page()
            self.app.set_status("Image watermark applied")
            messagebox.showinfo("Success", "Watermark applied!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class RedactDialog(BaseDialog):
    """Permanently redact sensitive text."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Redact Content", "460x380")
        self._build()

    def _build(self):
        self._make_header("Redact Content", "🖍️")
        self._make_separator()
        ctk.CTkLabel(
            self,
            text="WARNING: Redaction permanently removes content.",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["danger"],
        ).pack(pady=2)

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        ctk.CTkLabel(
            form, text="Keywords (comma separated):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 3), anchor="w")
        self.keyword_entry = ctk.CTkEntry(
            form, font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=32,
            placeholder_text="e.g., confidential, password",
        )
        self.keyword_entry.pack(fill="x", padx=15, pady=(0, 5))

        ctk.CTkLabel(
            form, text="Regex pattern (optional):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(5, 3), anchor="w")
        self.regex_entry = ctk.CTkEntry(
            form, font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=32,
            placeholder_text="e.g., \\d{4}-\\d{4}",
        )
        self.regex_entry.pack(fill="x", padx=15, pady=(0, 5))

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(5, 10))
        ctk.CTkLabel(
            row, text="Style:", font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.style_var = ctk.StringVar(value="blackout")
        ctk.CTkSegmentedButton(
            row, values=["blackout", "whiteout"], variable=self.style_var,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            selected_color=self.app.colors["accent"], width=220,
        ).pack(side="left", padx=8)

        self._make_action_button("🖍️ Redact Now", self._redact)

    def _redact(self):
        keywords = [k.strip() for k in self.keyword_entry.get().split(",") if k.strip()]
        regex = self.regex_entry.get().strip()
        if not keywords and not regex:
            messagebox.showwarning("Warning", "Enter keywords or a regex.")
            return
        confirm = messagebox.askyesno(
            "Redact",
            "Redaction is permanent and cannot be undone.\nContinue?",
        )
        if not confirm:
            return
        try:
            from src.core.editor import PDFEditor

            fill = (0, 0, 0) if self.style_var.get() == "blackout" else (1, 1, 1)
            mode = self.style_var.get()
            n = 0
            if keywords:
                n += PDFEditor.redact_text(
                    self.app.pdf_manager.document, keywords, fill, mode
                )
            if regex:
                n += PDFEditor.redact_regex(
                    self.app.pdf_manager.document, regex, fill, mode
                )
            self.app.viewer._render_page()
            self.app.set_status(f"Redacted {n} item(s)")
            messagebox.showinfo("Redact", f"Redacted {n} item(s).")
            self.destroy()
        except ValueError as e:
            messagebox.showerror("Error", str(e))
        except Exception as e:
            messagebox.showerror("Error", str(e))


class BookmarksDialog(BaseDialog):
    """Manage document bookmarks / outline."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Bookmarks", "480x480")
        self.toc = []
        self._build()

    def _build(self):
        self._make_header("Bookmarks & Outline", "🔖")
        self._make_separator()

        list_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        list_frame.pack(fill="both", expand=True, padx=20, pady=5)

        self.toc_box = ctk.CTkTextbox(
            list_frame, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"], corner_radius=8,
        )
        self.toc_box.pack(fill="both", expand=True, padx=10, pady=10)

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=5)
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=8)
        self.title_entry = ctk.CTkEntry(
            row, font=ctk.CTkFont(size=12), placeholder_text="Title",
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6,
        )
        self.title_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.page_entry = ctk.CTkEntry(
            row, width=55, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6,
            justify="center",
        )
        self.page_entry.insert(
            0, str(self.app.viewer.current_page + 1)
        )
        self.page_entry.pack(side="left")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=5)
        for text, cmd in [("➕ Add", self._add), ("🗑️ Delete", self._delete),
                          ("⬆ Level Up", self._level_up), ("⬇ Level Down", self._level_down)]:
            ctk.CTkButton(
                btn_row, text=text, command=cmd,
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=self.app.colors["bg_card"],
                hover_color=self.app.colors["accent"],
                corner_radius=8, height=32,
            ).pack(side="left", fill="x", expand=True, padx=2)

        act_row = ctk.CTkFrame(self, fg_color="transparent")
        act_row.pack(fill="x", padx=20, pady=(5, 5))
        ctk.CTkButton(
            act_row, text="💾 Save", command=self._save,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=10, height=40,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(
            act_row, text="📤 Export", command=self._export,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8, height=40,
        ).pack(side="left", padx=4)
        ctk.CTkButton(
            act_row, text="📥 Import", command=self._import,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"],
            corner_radius=8, height=40,
        ).pack(side="left", padx=(4, 0))

        self._refresh()

    def _refresh(self):
        from src.core.editor import PDFEditor
        self.toc = PDFEditor.get_bookmarks(self.app.pdf_manager.document)
        self.toc_box.configure(state="normal")
        self.toc_box.delete("1.0", "end")
        for i, (level, title, page) in enumerate(self.toc):
            indent = "  " * (level - 1)
            self.toc_box.insert(
                "end", f"{i + 1}. {indent}{title} — page {page}\n"
            )
        self.toc_box.configure(state="disabled")

    def _add(self):
        title = self.title_entry.get().strip()
        if not title:
            messagebox.showwarning("Warning", "Enter a bookmark title.")
            return
        try:
            page = int(self.page_entry.get())
        except ValueError:
            messagebox.showerror("Error", "Invalid page number.")
            return
        self.toc.append([1, title, page])
        self._refresh()

    def _delete(self):
        selected = self._selected_index()
        if selected is None:
            return
        self.toc.pop(selected)
        self._refresh()

    def _level_up(self):
        selected = self._selected_index()
        if selected is None:
            return
        if self.toc[selected][0] > 1:
            self.toc[selected][0] -= 1
            self._refresh()

    def _level_down(self):
        selected = self._selected_index()
        if selected is None:
            return
        self.toc[selected][0] += 1
        self._refresh()

    def _selected_index(self):
        try:
            sel = self.toc_box.get("sel.first", "sel.last")
        except Exception:
            sel = ""
        if not sel:
            messagebox.showinfo("Bookmarks", "Select a bookmark first.")
            return None
        line = int(sel.split("\n")[0].split(".")[0]) - 1
        return line if 0 <= line < len(self.toc) else None

    def _save(self):
        try:
            from src.core.editor import PDFEditor
            PDFEditor.set_bookmarks(self.app.pdf_manager.document, self.toc)
            self.app.set_status(f"Saved {len(self.toc)} bookmark(s)")
            messagebox.showinfo("Success", "Bookmarks saved!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _export(self):
        out = filedialog.asksaveasfilename(
            title="Export Bookmarks", defaultextension=".txt",
            initialfile=f"{self.app.pdf_manager.base_name}_bookmarks.txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if not out:
            return
        try:
            from src.core.editor import PDFEditor
            PDFEditor.export_bookmarks(self.app.pdf_manager.document, out)
            messagebox.showinfo("Success", "Bookmarks exported!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _import(self):
        src = filedialog.askopenfilename(
            title="Import Bookmarks",
            filetypes=[("Text Files", "*.txt")],
        )
        if not src:
            return
        try:
            from src.core.editor import PDFEditor
            PDFEditor.import_bookmarks(self.app.pdf_manager.document, src)
            self._refresh()
            messagebox.showinfo("Success", "Bookmarks imported!")
        except Exception as e:
            messagebox.showerror("Error", str(e))


class MetadataDialog(BaseDialog):
    """View and edit document metadata."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Document Metadata", "460x420")
        self._build()

    def _build(self):
        self._make_header("Edit Metadata", "🏷️")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        self.entries = {}
        for i, key in enumerate(["title", "author", "subject", "keywords", "creator"]):
            label = ctk.CTkLabel(
                form, text=key.capitalize() + ":",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=self.app.colors["text_primary"],
            )
            label.pack(padx=15, pady=(8, 2), anchor="w")
            entry = ctk.CTkEntry(
                form, font=ctk.CTkFont(size=13),
                fg_color=self.app.colors["bg_dark"],
                border_color=self.app.colors["border"],
                corner_radius=6, height=30,
            )
            entry.pack(fill="x", padx=15, pady=(0, 4))
            self.entries[key] = entry

        meta = self.app.pdf_manager.get_metadata()
        for key, entry in self.entries.items():
            entry.insert(0, meta.get(key, ""))

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(
            row, text="💾 Save", command=self._save,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=10, height=40,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(
            row, text="🧹 Strip All", command=self._strip,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["danger"],
            hover_color="#c0392b", corner_radius=8, height=40,
        ).pack(side="left", padx=(4, 0))

    def _save(self):
        try:
            from src.core.editor import PDFEditor
            PDFEditor.update_metadata(
                self.app.pdf_manager.document,
                **{k: v.get().strip() for k, v in self.entries.items()},
            )
            self.app.set_status("Metadata updated")
            messagebox.showinfo("Success", "Metadata saved!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _strip(self):
        confirm = messagebox.askyesno(
            "Strip Metadata", "Remove all metadata? This cannot be undone."
        )
        if not confirm:
            return
        try:
            from src.core.editor import PDFEditor
            PDFEditor.strip_metadata(self.app.pdf_manager.document)
            self.app.set_status("Metadata stripped")
            messagebox.showinfo("Success", "Metadata removed!")
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class DocumentInfoDialog(BaseDialog):
    """Show document statistics and properties."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Document Info", "520x500")
        self._build()

    def _build(self):
        self._make_header("Document Information", "📊")
        self._make_separator()

        doc = self.app.pdf_manager.document
        from src.core.editor import PDFEditor

        meta = self.app.pdf_manager.get_metadata()
        words, chars = PDFEditor.word_char_count(doc)
        size = os.path.getsize(self.app.pdf_manager.current_path) if self.app.pdf_manager.current_path else 0
        perms = doc.permissions if hasattr(doc, "permissions") else None

        pdf_version = "—"
        try:
            if self.app.pdf_manager.current_path:
                with open(
                    self.app.pdf_manager.current_path, "rb"
                ) as f:
                    header = f.read(8)
                if header.startswith(b"%PDF-"):
                    pdf_version = header.decode("latin-1").strip("%PDF-")
        except Exception:
            pass

        lines = [
            ("Title", meta.get("title") or "—"),
            ("Author", meta.get("author") or "—"),
            ("Subject", meta.get("subject") or "—"),
            ("Creator", meta.get("creator") or "—"),
            ("Pages", str(doc.page_count)),
            ("Word Count", f"{words:,}"),
            ("Character Count", f"{chars:,}"),
            ("File Size", f"{size / 1024:.1f} KB"),
            ("PDF Version", pdf_version),
            ("Encrypted", "Yes" if doc.needs_pass else "No"),
            ("Print Allowed", "Yes" if perms and (perms & 4) else "No"),
        ]

        box = ctk.CTkTextbox(
            self, font=ctk.CTkFont(size=13), corner_radius=8,
            fg_color=self.app.colors["bg_medium"],
            text_color=self.app.colors["text_primary"],
            state="normal",
        )
        box.pack(fill="both", expand=True, padx=20, pady=10)
        for k, v in lines:
            box.insert("end", f"{k:<18}: {v}\n")
        box.configure(state="disabled")


class FormsDialog(BaseDialog):
    """Create and fill form fields."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Forms", "520x520")
        self._build()

    def _build(self):
        self._make_header("Form Fields", "🗂️")
        self._make_separator()

        # Existing fields
        list_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10,
        )
        list_frame.pack(fill="both", expand=True, padx=20, pady=5)
        self.fields_box = ctk.CTkTextbox(
            list_frame, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"], corner_radius=8,
        )
        self.fields_box.pack(fill="both", expand=True, padx=10, pady=10)

        # Add field form
        add_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        add_frame.pack(fill="x", padx=20, pady=5)
        row = ctk.CTkFrame(add_frame, fg_color="transparent")
        row.pack(fill="x", padx=10, pady=5)
        self.type_var = ctk.StringVar(value="text")
        ctk.CTkOptionMenu(
            row, values=["text", "checkbox", "combobox", "radio", "button"],
            variable=self.type_var, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"], width=110,
        ).pack(side="left", padx=(0, 5))
        self.field_name_entry = ctk.CTkEntry(
            row, font=ctk.CTkFont(size=12), placeholder_text="Field name",
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6,
        )
        self.field_name_entry.pack(side="left", fill="x", expand=True, padx=5)
        ctk.CTkButton(
            row, text="➕ Add", command=self._add_field,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=6,
            width=60, height=30,
        ).pack(side="left")

        fill_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        fill_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            fill_frame, text="Fill values (name=value, one per line):",
            font=ctk.CTkFont(size=12),
            text_color=self.app.colors["text_secondary"],
        ).pack(padx=15, pady=(8, 3), anchor="w")
        self.fill_box = ctk.CTkTextbox(
            fill_frame, height=70, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"], corner_radius=6,
        )
        self.fill_box.pack(fill="x", padx=15, pady=(0, 5))
        row = ctk.CTkFrame(fill_frame, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(0, 10))
        ctk.CTkButton(
            row, text="💾 Fill Fields", command=self._fill,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=8, height=32,
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))
        ctk.CTkButton(
            row, text="🔄 Reset", command=self._reset,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["danger"],
            corner_radius=8, height=32,
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        self._refresh_fields()

    def _refresh_fields(self):
        from src.core.editor import PDFEditor
        fields = PDFEditor.list_form_fields(self.app.pdf_manager.document)
        self.fields_box.configure(state="normal")
        self.fields_box.delete("1.0", "end")
        if not fields:
            self.fields_box.insert("end", "No form fields found.\n")
        for f in fields:
            self.fields_box.insert(
                "end",
                f"P{f['page']}  {f['name']}  ({f['type']}) = {f['value']}\n",
            )
        self.fields_box.configure(state="disabled")

    def _add_field(self):
        from src.core.editor import PDFEditor
        name = self.field_name_entry.get().strip()
        if not name:
            messagebox.showwarning("Warning", "Enter a field name.")
            return
        page = self.app.pdf_manager.document[self.app.viewer.current_page]
        rect = page.rect
        x0 = rect.x0 + rect.width * 0.15
        y0 = rect.y0 + rect.height * 0.25
        ok = PDFEditor.add_form_field(
            self.app.pdf_manager.document, self.app.viewer.current_page,
            self.type_var.get(), name, (x0, y0, x0 + 150, y0 + 30),
        )
        if ok:
            self.app.viewer._render_page()
            self._refresh_fields()
            self.app.set_status(f"Added field '{name}'")
        else:
            messagebox.showerror("Error", "Could not add field.")

    def _fill(self):
        from src.core.editor import PDFEditor
        data = {}
        for line in self.fill_box.get("1.0", "end").split("\n"):
            if "=" in line:
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip()
        if not data:
            messagebox.showwarning("Warning", "Enter name=value lines.")
            return
        n = PDFEditor.fill_form(self.app.pdf_manager.document, data)
        self.app.viewer._render_page()
        self._refresh_fields()
        self.app.set_status(f"Filled {n} field(s)")
        messagebox.showinfo("Forms", f"Filled {n} field(s).")

    def _reset(self):
        from src.core.editor import PDFEditor
        n = PDFEditor.reset_form(self.app.pdf_manager.document)
        self.app.viewer._render_page()
        self._refresh_fields()
        self.app.set_status(f"Reset {n} field(s)")


class PagePropsDialog(BaseDialog):
    """Crop, resize, reverse, or replace pages."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Page Properties", "500x520")
        self._build()

    def _build(self):
        self._make_header("Page Properties", "📄")
        self._make_separator()

        # Crop
        crop = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        crop.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            crop, text="Crop Margins (pt):",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        crop_row = ctk.CTkFrame(crop, fg_color="transparent")
        crop_row.pack(fill="x", padx=15, pady=(0, 5))
        self.margins = {}
        for i, side in enumerate(["left", "top", "right", "bottom"]):
            ctk.CTkLabel(
                crop_row, text=side.capitalize(),
                font=ctk.CTkFont(size=11),
                text_color=self.app.colors["text_secondary"],
            ).pack(side="left", padx=(0, 3))
            e = ctk.CTkEntry(
                crop_row, width=42, height=26, font=ctk.CTkFont(size=12),
                fg_color=self.app.colors["bg_dark"],
                border_color=self.app.colors["border"], justify="center",
            )
            e.insert(0, "0")
            e.pack(side="left", padx=(0, 6))
            self.margins[side] = e
        ctk.CTkButton(
            crop, text="✂️ Apply Crop", command=self._crop,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=30,
        ).pack(padx=15, pady=(0, 10))

        # Resize
        resize = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        resize.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            resize, text="Resize Page:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        rrow = ctk.CTkFrame(resize, fg_color="transparent")
        rrow.pack(fill="x", padx=15, pady=(0, 10))
        self.size_var = ctk.StringVar(value="A4")
        ctk.CTkOptionMenu(
            rrow, values=["A4", "Letter", "Legal", "Custom"],
            variable=self.size_var, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"], width=110,
        ).pack(side="left", padx=(0, 8))
        ctk.CTkLabel(
            rrow, text="W:", font=ctk.CTkFont(size=11),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.w_entry = ctk.CTkEntry(
            rrow, width=50, height=26, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], justify="center",
        )
        self.w_entry.insert(0, "595")
        self.w_entry.pack(side="left", padx=3)
        ctk.CTkLabel(
            rrow, text="H:", font=ctk.CTkFont(size=11),
            text_color=self.app.colors["text_secondary"],
        ).pack(side="left")
        self.h_entry = ctk.CTkEntry(
            rrow, width=50, height=26, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], justify="center",
        )
        self.h_entry.insert(0, "842")
        self.h_entry.pack(side="left", padx=3)
        ctk.CTkButton(
            rrow, text="↔ Resize", command=self._resize,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=30,
        ).pack(side="left", padx=8)

        # Reverse
        rev = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        rev.pack(fill="x", padx=20, pady=5)
        rev_row = ctk.CTkFrame(rev, fg_color="transparent")
        rev_row.pack(fill="x", padx=15, pady=10)
        ctk.CTkButton(
            rev_row, text="🔁 Reverse Page Order", command=self._reverse,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=34,
        ).pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            rev_row, text="🔄 Grayscale Copy", command=self._grayscale,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=34,
        ).pack(side="left", fill="x", expand=True, padx=(5, 0))

        # Replace page
        rep = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        rep.pack(fill="x", padx=20, pady=5)
        ctk.CTkLabel(
            rep, text="Replace Current Page From Another PDF:",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(padx=15, pady=(10, 5), anchor="w")
        rp = ctk.CTkFrame(rep, fg_color="transparent")
        rp.pack(fill="x", padx=15, pady=(0, 10))
        self.replace_path = ctk.CTkEntry(
            rp, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=28,
        )
        self.replace_path.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            rp, text="Browse", command=self._browse,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], width=70, height=28,
            corner_radius=6,
        ).pack(side="left")
        ctk.CTkButton(
            rep, text="🔁 Replace Page", command=self._replace,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], corner_radius=8, height=30,
        ).pack(padx=15, pady=(0, 10))

    def _browse(self):
        path = filedialog.askopenfilename(
            title="Select PDF", filetypes=[("PDF Files", "*.pdf")]
        )
        if path:
            self.replace_path.delete(0, "end")
            self.replace_path.insert(0, path)

    def _crop(self):
        try:
            from src.core.editor import PDFEditor
            vals = {k: float(e.get()) for k, e in self.margins.items()}
            PDFEditor.crop_pages(self.app.pdf_manager.document, **vals)
            self.app.viewer.load_document()
            self.app.set_status("Pages cropped")
            messagebox.showinfo("Success", "Pages cropped!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _resize(self):
        try:
            from src.core.editor import PDFEditor
            sizes = {
                "A4": (595, 842), "Letter": (612, 792), "Legal": (612, 1008),
            }
            if self.size_var.get() == "Custom":
                w, h = float(self.w_entry.get()), float(self.h_entry.get())
            else:
                w, h = sizes[self.size_var.get()]
            PDFEditor.resize_pages(self.app.pdf_manager.document, w, h)
            self.app.viewer.load_document()
            self.app.set_status("Pages resized")
            messagebox.showinfo("Success", "Pages resized!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _reverse(self):
        confirm = messagebox.askyesno("Reverse", "Reverse all pages?")
        if not confirm:
            return
        from src.core.editor import PDFEditor
        PDFEditor.reverse_pages(self.app.pdf_manager.document)
        self.app.viewer.load_document()
        self.app.sidebar.refresh_pages()
        self.app.set_status("Page order reversed")

    def _grayscale(self):
        out = filedialog.asksaveasfilename(
            title="Save Grayscale Copy", defaultextension=".pdf",
            initialfile=f"{self.app.pdf_manager.base_name}_grayscale.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if not out:
            return
        try:
            from src.core.editor import PDFEditor
            PDFEditor.to_grayscale(self.app.pdf_manager.document, out)
            self.app.set_status(f"Grayscale copy saved: {os.path.basename(out)}")
            messagebox.showinfo("Success", "Grayscale copy saved!")
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _replace(self):
        src = self.replace_path.get().strip()
        if not src or not os.path.exists(src):
            messagebox.showwarning("Warning", "Choose a source PDF.")
            return
        confirm = messagebox.askyesno(
            "Replace Page",
            f"Replace current page with page 1 of {os.path.basename(src)}?",
        )
        if not confirm:
            return
        try:
            from src.core.editor import PDFEditor
            PDFEditor.replace_page(
                self.app.pdf_manager.document,
                self.app.viewer.current_page, src,
            )
            self.app.viewer._render_page()
            self.app.set_status("Page replaced")
            messagebox.showinfo("Success", "Page replaced!")
        except Exception as e:
            messagebox.showerror("Error", str(e))


class PrintDialog(BaseDialog):
    """Print the document via the OS default printer."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Print", "420x300")
        self._build()

    def _build(self):
        self._make_header("Print", "🖨️")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=10)

        self.scope_var = ctk.StringVar(value="all")
        ctk.CTkRadioButton(
            form, text="All pages", variable=self.scope_var, value="all",
            font=ctk.CTkFont(size=13), fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=(10, 4), anchor="w")
        ctk.CTkRadioButton(
            form, text="Current page", variable=self.scope_var,
            value="current", font=ctk.CTkFont(size=13),
            fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=4, anchor="w")
        ctk.CTkRadioButton(
            form, text="Page range:", variable=self.scope_var, value="range",
            font=ctk.CTkFont(size=13), fg_color=self.app.colors["accent"],
        ).pack(padx=15, pady=4, anchor="w")
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=30, pady=(0, 10))
        self.range_entry = ctk.CTkEntry(
            row, font=ctk.CTkFont(size=13), width=160,
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=30,
            placeholder_text="e.g., 1-3, 5",
        )
        self.range_entry.pack(side="left")

        ctk.CTkLabel(
            self,
            text="Prints using your system default printer.",
            font=ctk.CTkFont(size=11),
            text_color=self.app.colors["text_muted"],
        ).pack(pady=2)

        self._make_action_button("🖨️ Print", self._print)

    def _print(self):
        try:
            import tempfile
            from src.core.editor import PDFEditor

            doc = self.app.pdf_manager.document
            scope = self.scope_var.get()
            tmp = tempfile.mktemp(suffix=".pdf")
            if scope == "all":
                doc.save(tmp, garbage=4, deflate=True)
            elif scope == "current":
                nd = fitz.open()
                nd.insert_pdf(
                    doc, from_page=self.app.viewer.current_page,
                    to_page=self.app.viewer.current_page,
                )
                nd.save(tmp, garbage=4, deflate=True)
                nd.close()
            else:
                rng = self.range_entry.get()
                indices = PDFEditor.parse_page_range(rng, doc.page_count)
                nd = fitz.open()
                for idx in indices:
                    nd.insert_pdf(doc, from_page=idx, to_page=idx)
                nd.save(tmp, garbage=4, deflate=True)
                nd.close()

            import os as _os
            _os.startfile(tmp, "print")
            self.app.set_status("Sent to printer")
            messagebox.showinfo(
                "Print",
                "Sent to printer. A temporary copy was used for printing.",
            )
            self.destroy()
        except Exception as e:
            messagebox.showerror("Error", str(e))


class BatchDialog(BaseDialog):
    """Batch-process an entire folder of PDFs."""

    def __init__(self, parent, app):
        super().__init__(parent, app, "Batch Processing", "520x480")
        self._build()

    def _build(self):
        self._make_header("Batch Process Folder", "🗃️")
        self._make_separator()

        form = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        form.pack(fill="x", padx=20, pady=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=(10, 5))
        ctk.CTkLabel(
            row, text="Operation:", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(side="left")
        self.op_var = ctk.StringVar(value="compress")
        ctk.CTkOptionMenu(
            row, values=["compress", "watermark", "convert to images", "encrypt"],
            variable=self.op_var, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            button_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"],
        ).pack(side="left", padx=8)

        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=15, pady=5)
        ctk.CTkLabel(
            row, text="Folder:", font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_primary"],
        ).pack(side="left")
        self.folder_entry = ctk.CTkEntry(
            row, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=30,
        )
        self.folder_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))
        ctk.CTkButton(
            row, text="Browse", command=self._browse,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.app.colors["bg_card"],
            hover_color=self.app.colors["accent"], width=80, height=30,
            corner_radius=6,
        ).pack(side="left")

        self.param_entry = ctk.CTkEntry(
            form, font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_dark"],
            border_color=self.app.colors["border"], corner_radius=6, height=30,
            placeholder_text="Extra: watermark text / password",
        )
        self.param_entry.pack(fill="x", padx=15, pady=5)

        self.log_box = ctk.CTkTextbox(
            self, font=ctk.CTkFont(size=12), height=140,
            fg_color=self.app.colors["bg_dark"],
            text_color=self.app.colors["text_primary"], corner_radius=8,
            state="disabled",
        )
        self.log_box.pack(fill="both", expand=True, padx=20, pady=8)

        self._make_action_button("▶ Run Batch", self._run)

    def _browse(self):
        path = filedialog.askdirectory(title="Select Folder")
        if path:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, path)

    def _log(self, msg):
        self.log_box.configure(state="normal")
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _run(self):
        folder = self.folder_entry.get().strip()
        if not folder or not os.path.isdir(folder):
            messagebox.showwarning("Warning", "Choose a valid folder.")
            return
        op = self.op_var.get()
        if op == "encrypt":
            password = self.param_entry.get().strip()
            if not password:
                messagebox.showwarning("Warning", "Please enter a password for batch encryption.")
                return
        else:
            password = self.param_entry.get()
        out_dir = os.path.join(folder, "_processed")
        os.makedirs(out_dir, exist_ok=True)

        pdfs = [f for f in os.listdir(folder) if f.lower().endswith(".pdf")]
        if not pdfs:
            messagebox.showwarning("Warning", "No PDF files in folder.")
            return

        from src.core.editor import PDFEditor
        from src.core.converter import PDFConverter

        ok = fail = 0
        for i, fname in enumerate(pdfs):
            src = os.path.join(folder, fname)
            try:
                doc = fitz.open(src)
                if op == "compress":
                    out = os.path.join(out_dir, f"compressed_{fname}")
                    PDFEditor.compress_pdf(doc, out, "medium")
                elif op == "watermark":
                    out = os.path.join(out_dir, f"watermarked_{fname}")
                    PDFEditor.add_watermark(
                        doc, self.param_entry.get() or "CONFIDENTIAL"
                    )
                    doc.save(out, garbage=4, deflate=True)
                elif op == "convert to images":
                    d = os.path.join(out_dir, fname[:-4])
                    PDFConverter.pdf_to_images(doc, d)
                    out = d
                elif op == "encrypt":
                    out = os.path.join(out_dir, f"encrypted_{fname}")
                    PDFEditor.encrypt_pdf(
                        doc, out, password, password,
                    )
                doc.close()
                self._log(f"✓ {fname} → {os.path.basename(out)}")
                ok += 1
            except Exception as e:
                self._log(f"✗ {fname}: {e}")
                fail += 1
        self.app.set_status(f"Batch done: {ok} ok, {fail} failed")
        messagebox.showinfo(
            "Batch Complete",
            f"Success: {ok}\nFailed: {fail}\nOutput folder:\n{out_dir}",
        )

class CrossPDFSearchDialog(BaseDialog):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Search Across PDFs", "700x500")
        self.results = []
        self._build()

    def _build(self):
        self._make_header("Search Across PDFs", "🔎")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=10)
        self.folder_entry = ctk.CTkEntry(row, placeholder_text="Folder containing PDFs")
        self.folder_entry.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row, text="Browse", width=80, command=self._browse).pack(side="left", padx=5)
        search_row = ctk.CTkFrame(self, fg_color="transparent")
        search_row.pack(fill="x", padx=20)
        self.query_entry = ctk.CTkEntry(search_row, placeholder_text="Text to find")
        self.query_entry.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(search_row, text="Search", width=90, command=self._search).pack(side="left", padx=5)
        self.results_box = ctk.CTkTextbox(self, height=300)
        self.results_box.pack(fill="both", expand=True, padx=20, pady=10)

    def _browse(self):
        path = filedialog.askdirectory(title="Choose PDF folder")
        if path:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, path)

    def _search(self):
        from src.utils.search import search_directory
        try:
            self.results = search_directory(
                self.folder_entry.get().strip(),
                self.query_entry.get().strip(),
            )
        except Exception as exc:
            messagebox.showerror("Search Error", str(exc))
            return
        self.results_box.delete("1.0", "end")
        if not self.results:
            self.results_box.insert("end", "No matches found.")
            return
        for result in self.results:
            self.results_box.insert(
                "end",
                f"{os.path.basename(result['path'])} — Page {result['page']}\n"
                f"{result['snippet']}\n\n",
            )


class OCRDialog(BaseDialog):
    def __init__(self, parent, app):
        super().__init__(parent, app, "OCR Current Page", "620x520")
        self._build()

    def _build(self):
        self._make_header("OCR Current Page", "🧠")
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", padx=20, pady=10)
        ctk.CTkLabel(row, text="Language code:").pack(side="left")
        self.language_entry = ctk.CTkEntry(row, width=100)
        self.language_entry.insert(0, "eng")
        self.language_entry.pack(side="left", padx=8)
        ctk.CTkButton(row, text="Recognize", command=self._recognize).pack(side="right")
        ctk.CTkButton(row, text="Save Text", width=90, command=self._save_text).pack(side="right", padx=5)
        self.output = ctk.CTkTextbox(self)
        self.output.pack(fill="both", expand=True, padx=20, pady=10)

    def _recognize(self):
        from src.utils.ocr import OCRUnavailableError, ocr_page
        try:
            text = ocr_page(
                self.app.pdf_manager.document,
                self.app.viewer.current_page,
                self.language_entry.get().strip() or "eng",
            )
        except Exception as exc:
            messagebox.showerror("OCR Error", str(exc))
            return
        self.output.delete("1.0", "end")
        self.output.insert("1.0", text)

    def _save_text(self):
        text = self.output.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("OCR", "Recognize text before saving.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt")],
        )
        if path:
            with open(path, "w", encoding="utf-8") as output:
                output.write(text)


class CompareDialog(BaseDialog):
    def __init__(self, parent, app):
        super().__init__(parent, app, "Side-by-Side Comparison", "900x650")
        self.left_path = ""
        self.right_path = ""
        self._build()

    def _build(self):
        self._make_header("Side-by-Side Comparison", "⇄")
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=15, pady=8)
        ctk.CTkButton(controls, text="Choose Left PDF", command=lambda: self._choose("left")).pack(side="left", padx=5)
        ctk.CTkButton(controls, text="Choose Right PDF", command=lambda: self._choose("right")).pack(side="left", padx=5)
        ctk.CTkButton(controls, text="Render", command=self._render).pack(side="right")
        self.canvas = ctk.CTkFrame(self)
        self.canvas.pack(fill="both", expand=True, padx=15, pady=8)

    def _choose(self, side):
        path = filedialog.askopenfilename(filetypes=[("PDF Files", "*.pdf")])
        if not path:
            return
        setattr(self, f"{side}_path", path)

    def _render(self):
        if not self.left_path or not self.right_path:
            messagebox.showwarning("Compare", "Choose both PDF files.")
            return
        for widget in self.canvas.winfo_children():
            widget.destroy()
        from PIL import Image, ImageTk
        import fitz
        pair = ctk.CTkFrame(self.canvas)
        pair.pack(fill="both", expand=True)
        for column, path in enumerate((self.left_path, self.right_path)):
            frame = ctk.CTkFrame(pair)
            frame.grid(row=0, column=column, sticky="nsew", padx=5)
            pair.grid_columnconfigure(column, weight=1)
            pair.grid_rowconfigure(0, weight=1)
            try:
                with fitz.open(path) as doc:
                    pix = doc[0].get_pixmap(matrix=fitz.Matrix(1.2, 1.2), alpha=False)
                    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    photo = ctk.CTkImage(light_image=image, dark_image=image, size=(pix.width, pix.height))
                    label = ctk.CTkLabel(frame, text="", image=photo)
                    label.image = photo
                    label.pack(fill="both", expand=True)
            except Exception as exc:
                ctk.CTkLabel(frame, text=f"Cannot render:\n{exc}").pack(pady=20)


class AboutDialog(BaseDialog):
    """About dialog with branding and developer credits."""

    APP_NAME = "hikmahPDF Pro"
    VERSION = "1.0.0"
    DEVELOPER = "Abu Saleh"
    DEVELOPER_ROLE = "Web & WordPress Developer"

    def __init__(self, parent, app):
        super().__init__(parent, app, f"About {self.APP_NAME}", "420x360")
        self._build()

    def _build(self):
        self._make_header(self.APP_NAME, "⚡")

        ctk.CTkLabel(
            self,
            text=f"Version {self.VERSION}",
            font=ctk.CTkFont(size=13),
            text_color=self.app.colors["text_secondary"],
        ).pack(pady=(0, 15))

        info_frame = ctk.CTkFrame(
            self, fg_color=self.app.colors["bg_medium"], corner_radius=10
        )
        info_frame.pack(fill="x", padx=25, pady=5)

        rows = [
            ("Developer", self.DEVELOPER),
            ("Profession", self.DEVELOPER_ROLE),
        ]
        for label, value in rows:
            row = ctk.CTkFrame(info_frame, fg_color="transparent")
            row.pack(fill="x", padx=15, pady=6)
            ctk.CTkLabel(
                row,
                text=label,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=self.app.colors["text_muted"],
                anchor="w",
                width=110,
            ).pack(side="left")
            ctk.CTkLabel(
                row,
                text=value,
                font=ctk.CTkFont(size=13),
                text_color=self.app.colors["text_primary"],
                anchor="w",
            ).pack(side="left", padx=(5, 0))

        ctk.CTkLabel(
            self,
            text="Built with Python · PyMuPDF · CustomTkinter",
            font=ctk.CTkFont(size=11),
            text_color=self.app.colors["text_muted"],
        ).pack(pady=(20, 8))

        ctk.CTkButton(
            self,
            text="OK",
            command=self.destroy,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["accent"],
            hover_color=self.app.colors["accent_hover"],
            corner_radius=8,
            height=36,
            width=140,
        ).pack(pady=(5, 15))