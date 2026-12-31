"""Pure helpers extracted from public StemWise PC common.py; unrelated IO removed."""
from __future__ import annotations
import json, math, re
from typing import Any

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


ARABIC_LANGUAGE_SUBTAGS = frozenset(
    {
        "ar",
        "ara",
        "aao",
        "abh",
        "abv",
        "acm",
        "acq",
        "acw",
        "acx",
        "acy",
        "adf",
        "aeb",
        "aec",
        "afb",
        "ajp",
        "apc",
        "apd",
        "arb",
        "arq",
        "ars",
        "ary",
        "arz",
        "auz",
        "avl",
        "ayh",
        "ayl",
        "ayn",
        "ayp",
        "pga",
        "shu",
        "ssh",
    }
)


def source_duration_ms(frames: int, sample_rate: int) -> int:
    if any(type(value) is not int or value <= 0 for value in (frames, sample_rate)):
        raise ValueError('Audio source timeline is invalid')
    return (frames * 2000 + sample_rate) // (sample_rate * 2)


def parse_strict_json_bytes(payload: bytes) -> Any:
    """Parse canonical external JSON: UTF-8, no BOM, duplicates, or NaN/Infinity."""

    if payload.startswith(b"\xef\xbb\xbf"):
        raise ValueError("JSON must not contain a UTF-8 byte-order mark")

    def object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        value: dict[str, Any] = {}
        for key, item in pairs:
            if key in value:
                raise ValueError(f"duplicate JSON property name {key!r}")
            value[key] = item
        return value

    def reject_constant(value: str) -> None:
        raise ValueError(f"non-finite JSON constant {value}")

    def finite_float(text: str) -> float:
        number = float(text)
        if not math.isfinite(number):
            raise ValueError('JSON numbers must be finite')
        return number

    try:
        text = payload.decode('utf-8', errors='strict')
        depth, in_string, escaped = 0, False, False
        for character in text:
            if in_string:
                if escaped:
                    escaped = False
                elif character == '\\':
                    escaped = True
                elif character == '"':
                    in_string = False
            elif character == '"':
                in_string = True
            elif character in '[{':
                depth += 1
                if depth > 64:
                    raise ValueError('JSON nesting exceeds 64 containers')
            elif character in ']}':
                depth -= 1
        value = json.loads(text, object_pairs_hook=object_without_duplicates,
                           parse_constant=reject_constant, parse_float=finite_float)
        pending = [value]
        nodes = 0
        while pending:
            item = pending.pop()
            nodes += 1
            if nodes > 1_000_000:
                raise ValueError('JSON structure exceeds the node budget')
            if isinstance(item, dict):
                pending.extend(item.keys())
                pending.extend(item.values())
            elif isinstance(item, list):
                pending.extend(item)
            elif isinstance(item, str):
                item.encode('utf-8', errors='strict')
        return value
    except (UnicodeError, RecursionError, OverflowError) as error:
        raise ValueError('JSON contains invalid Unicode, nesting or numbers') from error


def validate_video_id(value: str) -> str:
    if not VIDEO_ID_RE.fullmatch(value):
        raise ValueError(f"Invalid YouTube video ID: {value!r}")
    return value


def canonical_lyrics_language(value: str) -> str:
    """Use the app's Arabic tag and the standard English primary subtag."""

    primary, separator, suffix = value.partition("-")
    primary = primary.lower()
    if primary == "eng":
        return "en" + separator + suffix
    return "ar" if primary in ARABIC_LANGUAGE_SUBTAGS else value


def companion_language_roles(language, components=()):
    """Return (translation, IPA). None means the material languages still need review."""
    primary = canonical_lyrics_language(str(language or '').lower()).split('-', 1)[0]
    unknown = {'', 'und', 'mis', 'zxx'}
    if primary in unknown:
        return None, None
    if primary != 'mul':
        return primary != 'en', primary not in {'ar','en'}
    owners = {canonical_lyrics_language(str(tag).lower()).split('-', 1)[0] for tag in components or ()}
    if len(owners) < 2 or owners & (unknown | {'mul'}):
        return True, None
    return True, bool(owners - {'ar','en'})

