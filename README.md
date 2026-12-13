<div align="center">

# 📄 hikmahPDF Pro

**The modern, all-in-one desktop PDF editor & converter.**

Fast. Private. Runs 100% offline on your machine — built with Python, PyMuPDF & CustomTkinter.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-Fast%20Rendering-ffde57?style=for-the-badge)
![CustomTkinter](https://img.shields.io/badge/CustomTkinter-Modern%20UI-2ea44f?style=for-the-badge)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-All%20Rights%20Reserved-8b5cf6?style=for-the-badge)

---

**Edit · Annotate · Convert · Secure · Automate**

</div>

---

## ✨ Highlights

- 🖥️ **Beautiful modern UI** — a sleek, dark, tabbed interface that feels native
- 🔒 **Private by design** — every operation runs locally, nothing leaves your machine
- ⚡ **Blazing fast** — powered by PyMuPDF (MuPDF) rendering engine
- 📦 **Standalone** — ships as a single `.exe`, no Python required
- 🧩 **53+ tools** in one app — no more juggling a dozen PDF utilities
- ↶ Undo/redo, recovery backups, and unsaved-change protection
- 🧠 Optional local OCR, cross-PDF search, and side-by-side comparison
- 🗂️ Multi-document tabs and page thumbnail navigation

---

## 🛠️ Features

### ✏️ Edit
| Tool | Description |
|---|---|
| Annotate Page | Highlight, underline, strikeout, arrows & freehand drawing |
| Draw Signature | Sign documents with your mouse or touch |
| Add Text | Type anywhere on any page |
| Insert Image | Place images onto pages |
| Add / Delete / Duplicate Page | Full page management |
| Rotate Pages | Rotate any selection of pages |
| Extract Pages | Pull pages out into a new PDF |
| Find & Replace | Search and replace text across the document |
| Page Properties | Inspect and tweak page dimensions |

### 📦 Organize
- **Merge PDFs** — combine multiple files into one
- **Split PDF** — break a document apart by page ranges
- **Reorder Pages** — drag pages into a new order

### 🎨 Enhance
- **Text & Image Watermarks** — protect or brand your documents
- **Page Numbers & Header** — add numbered footers in one click
- **Compress** — shrink file size with adjustable quality
- **Flatten Annotations** — lock annotations into the page

### 🔒 Security
- **Add / Remove Password** — encrypt or decrypt with a passphrase
- **Redact Content** — permanently remove sensitive information

### 🔄 Convert
| From | To |
|---|---|
| PDF | Images (PNG/JPG) |
| Images | PDF |
| PDF | Text (.txt) |
| PDF | Word (.docx) |
| PDF | Excel (.xlsx) |
| PDF | HTML |
| PDF | Markdown |

### 🗂️ Manage
- Document Info & Metadata editor
- Bookmark navigation & creation
- Fillable PDF forms
- Extract embedded images
- **Batch Process** — run operations over entire folders
- Built-in **Print** support

---

## 🚀 Getting Started

### Prerequisites
- Python **3.10+**
- (Optional) A modern Windows 10/11 machine for the `.exe` build

### 1. Install dependencies

```bash
git clone https://github.com/mdabusaleh1/hikmahpdf-pro.git
cd hikmahpdf-pro
pip install -r requirements.txt
```

### 2. Run the app

```bash
python main.py
```

---

## 📦 Building a Standalone EXE

Run the one-click build script — PyInstaller bundles everything into a single portable `.exe`:

```bat
build_exe.bat
```

> Drop an `icon.ico` into the `assets` folder before building to brand the executable.

**Output:** `dist\hikmahPDF Pro.exe`

---

## 🧪 Testing

Run the test suite to verify core functionality:

```bash
python -m pytest
```

---

## 🗂️ Project Structure

```
hikmahPDF Pro/
├── main.py                 # Entry point
├── build_exe.bat           # PyInstaller build script
├── requirements.txt        # Runtime dependencies
├── src/
│   ├── app.py              # Main application window
│   ├── core/
│   │   ├── editor.py       # Editing & annotation logic
│   │   ├── converter.py    # PDF → Word/Excel/HTML/Markdown
│   │   └── pdf_manager.py  # Document & page management
│   └── ui/
│       ├── sidebar.py      # Tool navigation
│       ├── toolbar.py      # Top toolbar
│       ├── viewer.py       # PDF rendering viewport
│       └── dialogs.py      # Modal dialogs
└── tests/                  # Unit tests
```

---

## 👨‍💻 Developer

**[Abu Saleh](https://github.com/mdabusaleh1)** — Web & WordPress Developer

---

## 📄 License

All rights reserved. Not licensed for redistribution without permission.
