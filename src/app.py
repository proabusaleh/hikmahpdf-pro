"""Main Application Window"""

import json
import os

import customtkinter as ctk
from src.ui.sidebar import Sidebar
from src.ui.viewer import PDFViewer
from src.ui.toolbar import Toolbar
from src.core.pdf_manager import PDFManager
from src.utils.helpers import config_dir

DARK_COLORS = {
    "bg_dark": "#0f0f14",
    "bg_medium": "#1a1a24",
    "bg_light": "#252535",
    "bg_card": "#2a2a3d",
    "success": "#00b894",
    "warning": "#fdcb6e",
    "danger": "#e17055",
    "text_primary": "#ffffff",
    "text_secondary": "#a0a0b8",
    "text_muted": "#6c6c80",
    "border": "#3a3a50",
}

LIGHT_COLORS = {
    "bg_dark": "#eef0f5",
    "bg_medium": "#f7f8fb",
    "bg_light": "#ffffff",
    "bg_card": "#ffffff",
    "success": "#00b894",
    "warning": "#f39c12",
    "danger": "#e17055",
    "text_primary": "#1a1a24",
    "text_secondary": "#55556a",
    "text_muted": "#90909e",
    "border": "#d5d9e5",
}


class PDFEditorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Global error handling for Tk callbacks ---
        self.report_callback_exception = self._on_callback_error

        # --- Load saved settings ---
        self.settings_path = os.path.join(config_dir(), "settings.json")
        saved = self._load_settings()

        self.theme = saved.get("theme", "dark")
        self.accent = saved.get("accent", "#6c5ce7")

        # --- Theme & Appearance ---
        ctk.set_appearance_mode(self.theme)
        ctk.set_default_color_theme("blue")

        # --- Window Configuration ---
        self.title("⚡ hikmahPDF Pro")
        self.geometry("1400x850")
        self.minsize(1000, 650)

        # --- Color Palette ---
        self.colors = self._build_colors()

        self.configure(fg_color=self.colors["bg_dark"])

        # --- Core Manager ---
        self.pdf_manager = PDFManager()

        # --- Status Variable ---
        self.status_var = ctk.StringVar(value="Ready — Open a PDF to get started")

        # --- Build UI ---
        self._build_layout()

    def _load_settings(self) -> dict:
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if not isinstance(data, dict):
                        return {}
                    theme = data.get("theme")
                    accent = data.get("accent")
                    if theme not in ("dark", "light"):
                        theme = "dark"
                    if not isinstance(accent, str) or not (
                        len(accent) == 7 and accent.startswith("#")
                        and all(c in "0123456789abcdefABCDEF" for c in accent[1:])
                    ):
                        accent = "#6c5ce7"
                    return {"theme": theme, "accent": accent}
        except Exception:
            pass
        return {}

    def _on_callback_error(self, exc, val, tb):
        """Handle exceptions raised inside Tk event callbacks."""
        from src.utils.logger import get_logger

        logger = get_logger("ui")
        if tb is not None:
            logger.error(
                "Error in callback: %s", val, exc_info=(exc, val, tb)
            )
        else:
            logger.error("Error in callback: %s (%s)", val, exc)
        try:
            import traceback as tb_mod
            tb_mod.print_exception(exc, val, tb)
        except Exception:
            pass
        try:
            from tkinter import messagebox
            from src.utils.logger import log_path

            messagebox.showerror(
                "Unexpected Error",
                f"Something went wrong:\n\n{val}\n\n"
                f"Log: {log_path()}",
            )
        except Exception:
            pass

    def _save_settings(self):
        try:
            with open(self.settings_path, "w", encoding="utf-8") as f:
                json.dump(
                    {"theme": self.theme, "accent": self.accent}, f, indent=2
                )
        except Exception:
            pass

    def _build_colors(self) -> dict:
        base = dict(LIGHT_COLORS if self.theme == "light" else DARK_COLORS)
        base.update({
            "accent": self.accent,
            "accent_hover": self._lighten(self.accent, 0.12),
            "accent_light": self._lighten(self.accent, 0.38),
        })
        return base

    @staticmethod
    def _lighten(hex_color: str, factor: float) -> str:
        """Lighten a hex color by mixing with white."""
        try:
            h = hex_color.lstrip("#")
            r = int(h[0:2], 16)
            g = int(h[2:4], 16)
            b = int(h[4:6], 16)
            r = int(r + (255 - r) * factor)
            g = int(g + (255 - g) * factor)
            b = int(b + (255 - b) * factor)
            return f"#{r:02x}{g:02x}{b:02x}"
        except Exception:
            return hex_color

    def toggle_theme(self):
        """Toggle between dark and light appearance mode."""
        self.theme = "light" if self.theme == "dark" else "dark"
        ctk.set_appearance_mode(self.theme)
        self.colors = self._build_colors()
        self._save_settings()
        self._rebuild_ui()

    def change_accent(self, hex_color: str):
        """Change the accent color and rebuild the UI."""
        self.accent = hex_color
        self.colors = self._build_colors()
        self._save_settings()
        self._rebuild_ui()

    def open_file(self, filepath: str):
        """Open a PDF file from a path."""
        from src.utils.recent import RecentFiles

        try:
            self.set_status(f"Opening {os.path.basename(filepath)}...")
            self.pdf_manager.open_pdf(filepath)
            RecentFiles().add(filepath)
            self.viewer.load_document()
            self.sidebar.refresh_pages()
            total = self.pdf_manager.page_count
            self.set_status(
                f"Opened: {os.path.basename(filepath)} — {total} pages"
            )
            self.update_page_info(1, total)
        except Exception as e:
            from tkinter import messagebox
            messagebox.showerror("Error", f"Failed to open PDF:\n{str(e)}")
            self.set_status("Error opening file")

    def _rebuild_ui(self):
        """Destroy and rebuild the main UI after a theme/accent change."""
        if hasattr(self, "main_container"):
            self.main_container.destroy()
        self.configure(fg_color=self.colors["bg_dark"])
        self._build_layout()
        if self.pdf_manager.is_loaded:
            self.viewer.load_document()
            self.sidebar.refresh_pages()
            self.update_page_info(
                self.viewer.current_page + 1, self.pdf_manager.page_count
            )

    def _build_layout(self):
        """Construct the main application layout."""
        # Main container
        self.main_container = ctk.CTkFrame(
            self, fg_color="transparent", corner_radius=0
        )
        self.main_container.pack(fill="both", expand=True, padx=0, pady=0)

        # Top toolbar
        self.toolbar = Toolbar(self.main_container, self)
        self.toolbar.pack(fill="x", padx=10, pady=(10, 5))

        # Content area (sidebar + viewer)
        self.content_frame = ctk.CTkFrame(
            self.main_container, fg_color="transparent", corner_radius=0
        )
        self.content_frame.pack(fill="both", expand=True, padx=10, pady=5)
        self.content_frame.grid_columnconfigure(1, weight=1)
        self.content_frame.grid_rowconfigure(0, weight=1)

        # Sidebar
        self.sidebar = Sidebar(self.content_frame, self)
        self.sidebar.grid(row=0, column=0, sticky="nsw", padx=(0, 5))

        # PDF Viewer
        self.viewer = PDFViewer(self.content_frame, self)
        self.viewer.grid(row=0, column=1, sticky="nsew")

        # Status bar
        self._build_status_bar()

    def _build_status_bar(self):
        """Build the bottom status bar."""
        self.status_bar = ctk.CTkFrame(
            self.main_container,
            fg_color=self.colors["bg_medium"],
            height=32,
            corner_radius=8,
        )
        self.status_bar.pack(fill="x", padx=10, pady=(5, 10))
        self.status_bar.pack_propagate(False)

        status_label = ctk.CTkLabel(
            self.status_bar,
            textvariable=self.status_var,
            font=ctk.CTkFont(size=12),
            text_color=self.colors["text_secondary"],
            anchor="w",
        )
        status_label.pack(side="left", padx=15, fill="x", expand=True)

        self.page_info_var = ctk.StringVar(value="")
        page_label = ctk.CTkLabel(
            self.status_bar,
            textvariable=self.page_info_var,
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=self.colors["accent_light"],
        )
        page_label.pack(side="right", padx=15)

    def set_status(self, message: str):
        """Update status bar message."""
        self.status_var.set(message)
        self.update_idletasks()

    def update_page_info(self, current: int, total: int):
        """Update page counter in status bar."""
        self.page_info_var.set(f"Page {current} of {total}")