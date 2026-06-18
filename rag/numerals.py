"""Chinese / Arabic numeral parsing for the Taiwan Building Code corpus.

The法條 writes quantities in several forms; we normalise all of them to plain
float values so an answer and its source can be compared by *value*, regardless
of how the digits are written (一六○○ and 1600 are the same number):

    positional CJK digits   一六○○ = 1600   二四○○ = 2400   六五○ = 650
    grouped CJK             六十 = 60   一百二十 = 120   十八 = 18   二十五 = 25
    decimals               一‧五 = 1.5   ○‧八五 = 0.85   七點五 = 7.5
    percentages            百分之六十 -> 60   百分之○‧八五 -> 0.85
    fractions              八分之一 = 0.125   五分之一 = 0.2
    plain Arabic           1600   1.5   60   (full-width １６００ also handled)

Used by:
    * the loader, to decide which table cells are values (table flattening)
    * the chatbot, to verify the numbers it states actually appear in the source
    * the test suite, to compare expected vs. answered values by magnitude
"""
from __future__ import annotations

import re

# Zero is written several ways in these PDFs: ○ (U+25CB), 〇 (U+3007), 零, ０.
_DIGIT = {
    "〇": 0, "零": 0, "○": 0, "０": 0, "०": 0,
    "一": 1, "二": 2, "兩": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
}
_MULT = {"十": 10, "百": 100, "千": 1000, "萬": 10000}
_DECIMAL_SEP = "‧點．."
_DIGIT_CHARS = "".join(_DIGIT) + "".join(_MULT)

# A run of CJK numeral characters, optionally with a decimal tail.
_CJK_NUM_RE = re.compile(
    rf"[{_DIGIT_CHARS}]+(?:[{_DECIMAL_SEP}][{''.join(_DIGIT)}]+)?"
)
_PERCENT_RE = re.compile(
    rf"百分之([{_DIGIT_CHARS}]+(?:[{_DECIMAL_SEP}][{''.join(_DIGIT)}]+)?)"
)
_FRACTION_RE = re.compile(rf"([{_DIGIT_CHARS}]+)分之([{_DIGIT_CHARS}]+)")
_ARABIC_RE = re.compile(r"\d+(?:\.\d+)?")

# Units that mark an Arabic number as a real measurement (not a list marker).
_UNIT_RE = re.compile(
    r"(?:公尺|公分|公釐|毫米|公斤|噸|立方公尺|平方公尺|度|歐姆|伏特|安培|"
    r"層|樓|％|%|百分|分之|秒|分鐘|小時|年|戶|人|處|座)"
)

_FULLWIDTH = {ord("０") + i: ord("0") + i for i in range(10)}


def _parse_int(tok: str) -> float | None:
    """Parse a CJK integer string (grouped if it has 十/百/千, else positional)."""
    if any(m in tok for m in _MULT):
        total = section = number = 0
        for ch in tok:
            if ch in _DIGIT:
                number = _DIGIT[ch]
            elif ch in _MULT:
                if ch == "萬":
                    total += (section + number) * _MULT[ch]
                    section = number = 0
                else:
                    section += (number or 1) * _MULT[ch]
                    number = 0
        return float(total + section + number)
    digits = "".join(str(_DIGIT[ch]) for ch in tok if ch in _DIGIT)
    return float(digits) if digits else None


def _parse_token(tok: str) -> float | None:
    """Parse one CJK numeral token, handling an optional decimal tail."""
    sep = next((c for c in tok if c in _DECIMAL_SEP), None)
    if sep:
        int_part, _, frac_part = tok.partition(sep)
        ip = _parse_int(int_part) if int_part else 0.0
        frac_digits = "".join(str(_DIGIT[c]) for c in frac_part if c in _DIGIT)
        if ip is None or not frac_digits:
            return None
        return ip + int(frac_digits) / (10 ** len(frac_digits))
    return _parse_int(tok)


def looks_numeric(text: str) -> bool:
    """True if the string is essentially a number (used to spot table value cells)."""
    return bool(extract_numbers(text))


def extract_numbers(text: str) -> set[float]:
    """Return every numeric value mentioned in *text*, CJK or Arabic, by magnitude."""
    values: set[float] = set()
    s = text

    for m in _PERCENT_RE.finditer(s):
        v = _parse_token(m.group(1))
        if v is not None:
            values.add(v)
    s = _PERCENT_RE.sub(" ", s)

    for m in _FRACTION_RE.finditer(s):
        den, num = _parse_token(m.group(1)), _parse_token(m.group(2))
        if den and num is not None and den != 0:
            values.add(num / den)
    s = _FRACTION_RE.sub(" ", s)

    for m in _CJK_NUM_RE.finditer(s):
        v = _parse_token(m.group(0))
        if v is not None:
            values.add(v)
    s = _CJK_NUM_RE.sub(" ", s)

    for m in _ARABIC_RE.finditer(s.translate(_FULLWIDTH)):
        values.add(float(m.group(0)))
    return values


def extract_measurements(text: str) -> set[float]:
    """Like extract_numbers, but drop noise (list markers, bare single digits).

    Keeps CJK numerals that carry real magnitude (>=2 digit chars, a 十/百/千
    multiplier, a decimal, a percentage or a fraction) plus Arabic numbers that
    are followed by a unit. This is what the verifier compares, so that "1." or a
    lone 一 in a numbered list doesn't get treated as a code value.
    """
    values: set[float] = set()

    for m in _PERCENT_RE.finditer(text):
        v = _parse_token(m.group(1))
        if v is not None:
            values.add(v)
    s = _PERCENT_RE.sub(" ", text)

    for m in _FRACTION_RE.finditer(s):
        den, num = _parse_token(m.group(1)), _parse_token(m.group(2))
        if den and num is not None and den != 0:
            values.add(num / den)
    s = _FRACTION_RE.sub(" ", s)

    for m in _CJK_NUM_RE.finditer(s):
        tok = m.group(0)
        digit_chars = [c for c in tok if c in _DIGIT or c in _MULT]
        significant = (
            len(digit_chars) >= 2
            or any(mu in tok for mu in _MULT)
            or any(d in tok for d in _DECIMAL_SEP)
        )
        if significant:
            v = _parse_token(tok)
            if v is not None:
                values.add(v)
    # Strip CJK numerals before scanning for Arabic, so a full-width zero inside a
    # token like 一六○０ isn't re-picked up as a stray "0".
    s = _CJK_NUM_RE.sub(" ", s)

    half = s.translate(_FULLWIDTH)
    for m in _ARABIC_RE.finditer(half):
        tail = half[m.end():m.end() + 6]
        if _UNIT_RE.match(tail.lstrip()):
            values.add(float(m.group(0)))
    return values


def unsupported_values(answer: str, context: str, tol: float = 1e-6) -> set[float]:
    """Values stated in *answer* that don't appear (by magnitude) in *context*."""
    ctx = extract_numbers(context)
    out = set()
    for a in extract_measurements(answer):
        if not any(abs(a - c) <= tol * max(1.0, abs(c)) for c in ctx):
            out.add(a)
    return out
