"""Stable occurrence identity extracted from public StemWise PC lyrics_alignment.py."""
from __future__ import annotations
import copy, hashlib, json, re
from typing import Any, Mapping, Sequence
from stemwise_engine.common import validate_video_id
from stemwise_engine.lyrics_normalize import performance_lines as _physical_lines
from stemwise_engine.lyrics_tokenization import TOKENIZATION_VERSION, display_words, lexical_authority_sha256

LEXICAL_MAPPING_VERSION = 4


_LEXICAL_MAPPING_CORE_KEYS = (
    "mappingVersion",
    "tokenizationVersion",
    "videoId",
    "lexicalAuthoritySha256",
    "authorityLines",
    "performedOccurrences",
)


def _sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _sha256_text(text: str) -> str:
    return _sha256_bytes(text.encode("utf-8"))


def _mapping_id(
    kind: str,
    video_id: str,
    authority_sha256: str,
    *indices: int,
) -> str:
    identity = "\0".join(
        (kind, video_id, authority_sha256, *(str(index) for index in indices))
    )
    return f"{kind}-{_sha256_text(identity)[:24]}"


def build_lexical_occurrence_mapping(
    video_id: str,
    original: Mapping[str, Any],
    source_physical_indices: Sequence[int],
) -> dict[str, Any]:
    """Build the text-free stable-ID map for one performed line sequence."""

    video_id = validate_video_id(video_id)
    if original.get("format") != "plain" or not isinstance(original.get("text"), str):
        raise ValueError("lexical occurrence mapping requires a plain original track")
    authority_sha256 = lexical_authority_sha256(original)
    physical = _physical_lines(original["text"])
    authority_lines: list[dict[str, Any]] = []
    for source, line in enumerate(physical):
        line_id = _mapping_id("line", video_id, authority_sha256, source)
        authority_lines.append(
            {
                "sourcePhysicalIndex": source,
                "lineId": line_id,
                "wordIds": [
                    _mapping_id("authority-word", video_id, authority_sha256, source, word)
                    for word, _ in enumerate(display_words(line))
                ],
            }
        )

    occurrences: list[dict[str, Any]] = []
    for performed, source in enumerate(source_physical_indices):
        if (
            type(source) is not int
            or source < 0
            or source >= len(authority_lines)
            or not authority_lines[source]["wordIds"]
        ):
            raise ValueError("performed occurrence references an invalid authority line")
        line = authority_lines[source]
        occurrence_id = _mapping_id(
            "occurrence", video_id, authority_sha256, performed, source
        )
        occurrences.append(
            {
                "performedIndex": performed,
                "sourcePhysicalIndex": source,
                "lineId": line["lineId"],
                "occurrenceId": occurrence_id,
                "words": [
                    {
                        "authorityWordId": authority_word_id,
                        "occurrenceWordId": _mapping_id(
                            "occurrence-word",
                            video_id,
                            authority_sha256,
                            performed,
                            source,
                            word,
                        ),
                    }
                    for word, authority_word_id in enumerate(line["wordIds"])
                ],
            }
        )
    if not occurrences:
        raise ValueError("performed occurrence mapping cannot be empty")
    return {
        "mappingVersion": LEXICAL_MAPPING_VERSION,
        "tokenizationVersion": TOKENIZATION_VERSION,
        "videoId": video_id,
        "lexicalAuthoritySha256": authority_sha256,
        "authorityLines": authority_lines,
        "performedOccurrences": occurrences,
    }


def _lexical_mapping_core(mapping: Mapping[str, Any]) -> dict[str, Any]:
    try:
        return {key: copy.deepcopy(mapping[key]) for key in _LEXICAL_MAPPING_CORE_KEYS}
    except (KeyError, TypeError) as error:
        raise ValueError("lexical occurrence mapping is malformed") from error


def lexical_mapping_identity(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Return the content identity shared by caches, state, and reports."""

    core = _lexical_mapping_core(mapping)
    if (
        core["mappingVersion"] != LEXICAL_MAPPING_VERSION
        or core["tokenizationVersion"] != TOKENIZATION_VERSION
        or re.fullmatch(r"[0-9a-f]{64}", str(core["lexicalAuthoritySha256"])) is None
    ):
        raise ValueError("lexical occurrence mapping identity is invalid")
    raw = json.dumps(
        core,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return {
        "mappingVersion": LEXICAL_MAPPING_VERSION,
        "tokenizationVersion": TOKENIZATION_VERSION,
        "lexicalAuthoritySha256": core["lexicalAuthoritySha256"],
        "mappingSha256": _sha256_bytes(raw),
    }


