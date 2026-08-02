"""Helper utilities for the PDF Editor."""

import os
from typing import Optional


def format_file_size(size_bytes: int) -> str:
    """Format file size in human-readable format."""
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 * 1024:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 * 1024 * 1024:
        return f"{size_bytes / (1024 * 1024):.1f} MB"
    else:
        return f"{size_bytes / (1024 * 1024 * 1024):.1f} GB"


def get_safe_filename(filepath: str) -> str:
    """Extract safe filename from path."""
    return os.path.basename(filepath)


def ensure_directory(directory: str):
    """Ensure a directory exists, create if necessary."""
    os.makedirs(directory, exist_ok=True)


def validate_page_number(page_num: int, total_pages: int) -> bool:
    """Validate if a page number is within range."""
    return 0 <= page_num < total_pages


def get_temp_path(filename: str) -> str:
    """Get a path in the system's temp directory."""
    import tempfile
    return os.path.join(tempfile.gettempdir(), filename)


def truncate_string(text: str, max_length: int = 50) -> str:
    """Truncate a string with ellipsis if too long."""
    if len(text) <= max_length:
        return text
    return text[: max_length - 3] + "..."


def config_dir() -> str:
    """Return an app-specific config directory, creating it if needed."""
    base = os.path.join(
        os.path.expanduser("~"), ".pdf_studio_pro"
    )
    os.makedirs(base, exist_ok=True)
    return base