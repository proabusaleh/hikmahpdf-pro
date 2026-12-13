"""Optional OCR support backed by the local Tesseract executable."""


class OCRUnavailableError(RuntimeError):
    pass


def ocr_page(document, page_index, language="eng"):
    try:
        import pytesseract
        from PIL import Image
    except ImportError as exc:
        raise OCRUnavailableError(
            "OCR requires pytesseract and the Tesseract executable."
        ) from exc

    import fitz

    pix = document[page_index].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    try:
        return pytesseract.image_to_string(image, lang=language)
    except Exception as exc:
        raise OCRUnavailableError(
            "OCR could not run. Ensure Tesseract OCR is installed and in PATH."
        ) from exc
