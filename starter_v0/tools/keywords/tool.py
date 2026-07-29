from __future__ import annotations

from collections import Counter
import re
from typing import Any

from tools._shared import fold_text


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "by", "for", "from", "in", "is", "of", "on", "or", "the", "to",
    "ban", "bao", "can", "cho", "co", "cua", "duoc", "gi", "giup", "la", "lam", "minh", "mot", "nay",
    "nen", "nhung", "the", "thi", "trong", "va", "ve", "voi",
}


def extract_keywords(text: str = "", max_keywords: int = 5) -> dict[str, Any]:
    """Return frequent, non-stopword tokens from user-supplied text."""
    limit = max(1, min(int(max_keywords or 5), 20))
    tokens = re.findall(r"[a-z0-9]+", fold_text(text))
    counts = Counter(token for token in tokens if len(token) > 1 and token not in STOPWORDS)
    keywords = [token for token, _ in counts.most_common(limit)]
    return {
        "tool": "extract_keywords",
        "keywords": keywords,
        "keyword_count": len(keywords),
    }
