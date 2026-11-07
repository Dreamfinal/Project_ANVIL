"""Example files given to an agent (phase 3 step 4).

PDF examples are read into plain text once, when they are attached, so every AI tool gets the same
words (Codex and Claude read PDFs differently, and some cannot read them at all). The text is stored
as its own blob next to the PDF and placed beside it in the job folder: ตัวอย่าง/ข่าว.pdf.txt
"""

from __future__ import annotations

import io
import re
from typing import Any

PDF_TEXT_MAX = 2_000_000  # characters kept from one PDF


def pdf_text(data: bytes) -> dict[str, Any]:
    """{text, pages}; raises ValueError when the file is not a PDF that can be opened."""
    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError:  # pragma: no cover - listed in requirements.txt
        raise ValueError("Server ยังไม่ได้ติดตั้ง pypdf (pip install -r server/requirements.txt)") from None
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                reader.decrypt("")
            except Exception:
                raise ValueError("PDF นี้ใส่รหัสผ่านไว้ อ่านไม่ได้") from None
        parts = []
        for i, page in enumerate(reader.pages, 1):
            try:
                t = page.extract_text() or ""
            except Exception:
                t = ""
            parts.append(f"===== หน้า {i} =====\n{t.strip()}\n")
    except (PdfReadError, ValueError, KeyError, TypeError) as e:
        if isinstance(e, ValueError) and "รหัสผ่าน" in str(e):
            raise
        raise ValueError(f"เปิดไฟล์ PDF ไม่ได้ ({type(e).__name__})") from None
    text = "\n".join(parts)
    words = len(re.sub(r"===== หน้า \d+ =====", "", text).split())
    if len(text) > PDF_TEXT_MAX:
        text = text[:PDF_TEXT_MAX] + "\n(ข้อความยาวเกิน ตัดไว้แค่นี้)\n"
    return {"text": text, "pages": len(parts), "words": words}
