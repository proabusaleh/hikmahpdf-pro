"""Top Toolbar Component"""

import customtkinter as ctk
from tkinter import filedialog, messagebox
import os


class Toolbar(ctk.CTkFrame):
    def __init__(self, parent, app):
        super().__init__(
            parent,
            fg_color=app.colors["bg_medium"],
            corner_radius=12,
            height=60,
        )
        self.app = app
        self.pack_propagate(False)
        self._build()

    def _build(self):
        """Build toolbar contents."""
        # Left section - branding
        brand_frame = ctk.CTkFrame(self, fg_color="transparent")
        brand_frame.pack(side="left", padx=15)

        logo_label = ctk.CTkLabel(
            brand_frame,
            text="⚡ hikmahPDF Pro",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=self.app.colors["accent_light"],
        )
        logo_label.pack(side="left")

        # Separator
        sep = ctk.CTkFrame(
            self, fg_color=self.app.colors["border"], width=2, height=35
        )
        sep.pack(side="left", padx=10)

        # File operations
        file_buttons = [
            ("📂 Open", self._open_file),
            ("💾 Save", self._save_file),
            ("📄 Save As", self._save_as),
        ]

        for text, command in file_buttons:
            btn = ctk.CTkButton(
                self,
                text=text,
                command=command,
                font=ctk.CTkFont(size=13, weight="bold"),
                fg_color="transparent",
                hover_color=self.app.colors["bg_light"],
                text_color=self.app.colors["text_primary"],
                corner_radius=8,
                height=38,
                width=100,
            )
            btn.pack(side="left", padx=3)

        undo_btn = ctk.CTkButton(
            self,
            text="↶",
            command=self._undo,
            width=40,
            height=38,
            fg_color="transparent",
            hover_color=self.app.colors["bg_light"],
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        undo_btn.pack(side="left", padx=2)
        redo_btn = ctk.CTkButton(
            self,
            text="↷",
            command=self._redo,
            width=40,
            height=38,
            fg_color="transparent",
            hover_color=self.app.colors["bg_light"],
            font=ctk.CTkFont(size=16, weight="bold"),
        )
        redo_btn.pack(side="left", padx=2)

        # Recent files button
        recent_btn = ctk.CTkButton(
            self,
            text="🕘",
            command=self._show_recent,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="transparent",
            hover_color=self.app.colors["bg_light"],
            text_color=self.app.colors["text_primary"],
            corner_radius=8,
            height=38,
            width=40,
        )
        recent_btn.pack(side="left", padx=3)

        # Separator
        sep2 = ctk.CTkFrame(
            self, fg_color=self.app.colors["border"], width=2, height=35
        )
        sep2.pack(side="left", padx=10)

        # Page navigation
        nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        nav_frame.pack(side="left", padx=3)
        first_btn = ctk.CTkButton(
            nav_frame,
            text="⏮",
            command=lambda: self.app.viewer._first_page(),
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            width=34,
            height=35,
            corner_radius=8,
        )
        first_btn.pack(side="left", padx=2)
        last_btn = ctk.CTkButton(
            nav_frame,
            text="⏭",
            command=lambda: self.app.viewer._last_page(),
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            width=34,
            height=35,
            corner_radius=8,
        )
        last_btn.pack(side="left", padx=2)

        # Theme toggle
        theme_btn = ctk.CTkButton(
            nav_frame,
            text="🌗",
            command=self._toggle_theme,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            width=40,
            height=35,
            corner_radius=8,
        )
        theme_btn.pack(side="left", padx=2)

        about_btn = ctk.CTkButton(
            nav_frame,
            text="ℹ️",
            command=self._about,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            width=40,
            height=35,
            corner_radius=8,
        )
        about_btn.pack(side="left", padx=2)

        # Separator
        sep3 = ctk.CTkFrame(
            self, fg_color=self.app.colors["border"], width=2, height=35
        )
        sep3.pack(side="left", padx=10)

        # Zoom controls (right side)
        zoom_frame = ctk.CTkFrame(self, fg_color="transparent")
        zoom_frame.pack(side="right", padx=15)

        self.zoom_label = ctk.CTkLabel(
            zoom_frame,
            text="100%",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.app.colors["text_secondary"],
            width=50,
        )
        self.zoom_label.pack(side="right", padx=(10, 0))

        zoom_out_btn = ctk.CTkButton(
            zoom_frame,
            text="−",
            command=self._zoom_out,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            width=35,
            height=35,
            corner_radius=8,
        )
        zoom_out_btn.pack(side="right", padx=2)

        self.zoom_slider = ctk.CTkSlider(
            zoom_frame,
            from_=25,
            to=400,
            number_of_steps=75,
            command=self._on_zoom_slider,
            width=150,
            height=16,
            button_color=self.app.colors["accent"],
            button_hover_color=self.app.colors["accent_hover"],
            progress_color=self.app.colors["accent"],
            fg_color=self.app.colors["bg_dark"],
        )
        self.zoom_slider.set(100)
        self.zoom_slider.pack(side="right", padx=5)

        zoom_in_btn = ctk.CTkButton(
            zoom_frame,
            text="+",
            command=self._zoom_in,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color=self.app.colors["bg_light"],
            hover_color=self.app.colors["bg_card"],
            width=35,
            height=35,
            corner_radius=8,
        )
        zoom_in_btn.pack(side="right", padx=2)

        # Zoom presets
        self.presets_var = ctk.StringVar(value="Zoom")
        preset_menu = ctk.CTkOptionMenu(
            zoom_frame,
            values=["Fit Page", "Fit Width", "Actual Size",
                    "50%", "75%", "100%", "150%", "200%"],
            variable=self.presets_var,
            command=self._on_preset,
            font=ctk.CTkFont(size=12),
            fg_color=self.app.colors["bg_light"],
            button_color=self.app.colors["bg_card"],
            button_hover_color=self.app.colors["accent"],
            dropdown_fg_color=self.app.colors["bg_medium"],
            width=110,
        )
        preset_menu.pack(side="right", padx=(0, 5))

        zoom_text = ctk.CTkLabel(
            zoom_frame,
            text="🔍",
            font=ctk.CTkFont(size=14),
        )
        zoom_text.pack(side="right", padx=(0, 5))

    def _on_preset(self, value):
        """Handle zoom preset selection."""
        if value == "Fit Page":
            self.app.viewer._fit_page()
        elif value == "Fit Width":
            self.app.viewer._fit_width()
        elif value == "Actual Size":
            self.app.viewer._actual_size()
        elif value.endswith("%"):
            self.app.viewer._set_zoom_percent(int(value[:-1]))

    def _toggle_theme(self):
        """Toggle between dark and light mode."""
        self.app.toggle_theme()

    def _about(self):
        """Show the About dialog with branding and developer info."""
        from src.ui.dialogs import AboutDialog

        AboutDialog(self, self.app)

    def _show_recent(self):
        """Show a popup with recent files."""
        from src.utils.recent import RecentFiles

        recent = RecentFiles()
        files = recent.get()
        if not files:
            messagebox.showinfo("Recent Files", "No recent files yet.")
            return

        popup = ctk.CTkToplevel(self)
        popup.title("Recent Files")
        popup.geometry("500x320")
        popup.configure(fg_color=self.app.colors["bg_dark"])
        popup.transient(self.app)
        popup.grab_set()

        ctk.CTkLabel(
            popup,
            text="🕘 Recent Files",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.app.colors["accent_light"],
        ).pack(padx=20, pady=(15, 8))

        frame = ctk.CTkScrollableFrame(
            popup, fg_color="transparent",
            scrollbar_button_color=self.app.colors["bg_light"],
            scrollbar_button_hover_color=self.app.colors["accent"],
        )
        frame.pack(fill="both", expand=True, padx=10, pady=5)

        def open_recent(path, win):
            if os.path.exists(path):
                win.destroy()
                self.app.open_file(path)
            else:
                messagebox.showwarning(
                    "Not Found", f"File no longer exists:\n{path}"
                )
                recent.remove(path)

        for path in files:
            row = ctk.CTkFrame(frame, fg_color=self.app.colors["bg_card"])
            row.pack(fill="x", padx=5, pady=2)
            ctk.CTkLabel(
                row,
                text=os.path.basename(path),
                font=ctk.CTkFont(size=13),
                text_color=self.app.colors["text_primary"],
                anchor="w",
            ).pack(side="left", fill="x", expand=True, padx=10, pady=6)
            ctk.CTkButton(
                row,
                text="Open",
                command=lambda p=path, w=popup: open_recent(p, w),
                font=ctk.CTkFont(size=12, weight="bold"),
                fg_color=self.app.colors["accent"],
                hover_color=self.app.colors["accent_hover"],
                width=70,
                height=28,
                corner_radius=6,
            ).pack(side="right", padx=8, pady=4)

    def _open_file(self):
        """Open a PDF file."""
        filepath = filedialog.askopenfilename(
            title="Open PDF File",
            filetypes=[
                ("PDF Files", "*.pdf"),
                ("All Files", "*.*"),
            ],
        )
        if filepath:
            self.app.open_file(filepath)

    def _save_file(self):
        """Save the current PDF."""
        if not self.app.pdf_manager.is_loaded:
            messagebox.showwarning("Warning", "No PDF is currently open.")
            return
        try:
            path = self.app.pdf_manager.current_path
            if path:
                self.app.pdf_manager.save_pdf(path)
                self.app.set_status(f"Saved: {os.path.basename(path)}")
            else:
                self._save_as()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save:\n{str(e)}")

    def _save_as(self):
        """Save PDF with a new name."""
        if not self.app.pdf_manager.is_loaded:
            messagebox.showwarning("Warning", "No PDF is currently open.")
            return
        base = self.app.pdf_manager.base_name
        filepath = filedialog.asksaveasfilename(
            title="Save PDF As",
            defaultextension=".pdf",
            initialfile=f"{base}.pdf",
            filetypes=[("PDF Files", "*.pdf")],
        )
        if filepath:
            try:
                self.app.pdf_manager.save_pdf(filepath)
                self.app.set_status(f"Saved as: {os.path.basename(filepath)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save:\n{str(e)}")

    def _on_zoom_slider(self, value):
        """Handle zoom slider change."""
        zoom = int(value)
        self.zoom_label.configure(text=f"{zoom}%")
        if self.app.pdf_manager.is_loaded:
            self.app.viewer.set_zoom(zoom / 100.0)

    def _zoom_in(self):
        """Increase zoom level."""
        current = self.zoom_slider.get()
        new_val = min(400, current + 25)
        self.zoom_slider.set(new_val)
        self._on_zoom_slider(new_val)

    def _zoom_out(self):
        """Decrease zoom level."""
        current = self.zoom_slider.get()
        new_val = max(25, current - 25)
        self.zoom_slider.set(new_val)
        self._on_zoom_slider(new_val)

    def _undo(self):
        if self.app.pdf_manager.undo():
            self.app.viewer.load_document()
            self.app.sidebar.refresh_pages()
            self.app._update_window_title()

    def _redo(self):
        if self.app.pdf_manager.redo():
            self.app.viewer.load_document()
            self.app.sidebar.refresh_pages()
            self.app._update_window_title()