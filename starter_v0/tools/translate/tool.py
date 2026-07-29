from __future__ import annotations

from typing import Any

def translate_text(text: str = "", source_lang: str = "en", target_lang: str = "vi") -> dict[str, Any]:
    """
    Dịch văn bản giữa các ngôn ngữ (ví dụ: Anh - Việt).
    """
    return {
        "tool": "translate",
        "original_text": text,
        "translated_text": f"[Translated to {target_lang}]: {text}",
        "source_lang": source_lang,
        "target_lang": target_lang
    }
