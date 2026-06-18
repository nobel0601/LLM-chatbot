"""Normalise model output to Traditional Chinese (Taiwan).

qwen2.5:7b occasionally leaks Simplified characters (钢筋 instead of 鋼筋) even
when the prompt demands 繁體中文. This converts them back. Degrades to identity
if OpenCC isn't installed, so the app keeps working either way.
"""
from __future__ import annotations

from functools import lru_cache


@lru_cache(maxsize=1)
def _converter():
    from opencc import OpenCC

    return OpenCC("s2twp")  # Simplified -> Traditional (Taiwan, with phrase fixes)


def to_traditional(text: str) -> str:
    if not text:
        return text
    try:
        return _converter().convert(text)
    except Exception:
        return text
