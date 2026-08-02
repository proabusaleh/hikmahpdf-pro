#!/usr/bin/env python3
"""Modern PDF Editor & Converter - Entry Point"""

import os
import sys
import traceback

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.utils.logger import setup_logging


def _handle_fatal_exception(exc_type, exc_value, exc_tb):
    """Log any uncaught exception and notify the user instead of dying."""
    logger = setup_logging()
    try:
        logger.critical(
            "Unhandled exception: %s",
            exc_value,
            exc_info=(exc_type, exc_value, exc_tb),
        )
    except Exception:
        logger.critical("Unhandled exception: %s", exc_value)
    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk._default_root
        if root is not None:
            messagebox.showerror(
                "Unexpected Error",
                f"An unexpected error occurred:\n\n{exc_value}\n\n"
                f"Details were written to:\n{logger.handlers[0].baseFilename}",
                parent=root,
            )
    except Exception:
        pass
    try:
        print(
            traceback.format_exception(exc_type, exc_value, exc_tb),
            file=sys.stderr,
        )
    except Exception:
        pass


def main():
    setup_logging().info("Application starting")
    sys.excepthook = _handle_fatal_exception

    from src.app import PDFEditorApp

    try:
        app = PDFEditorApp()
        app.mainloop()
    except KeyboardInterrupt:
        pass
    except Exception:
        _handle_fatal_exception(*sys.exc_info())
    finally:
        setup_logging().info("Application closed")


if __name__ == "__main__":
    main()
