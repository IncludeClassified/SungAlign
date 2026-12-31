"""Synthetic repeated-phrase alignment; no recorded audio or acoustic model required.

The two made-up Arabic-script words and their emission rows are constructed
inputs, not predictions from a singing model. Each word has one demonstration
token; actual acoustic vocabularies can use several tokens per word.
"""
from __future__ import annotations

import json
from stemwise_engine.decoder import align_tokens
from stemwise_engine.lyrics_alignment import build_lexical_occurrence_mapping
from stemwise_engine.lyrics_tokenization import display_words

TEXT = "زوفا تيلو"
RECORDING = "abcdefghijk"  # A fictional 11-character format-compatible ID.
FRAME_MS = 100
# Blank = 0. Token 1 and token 2 correspond to the two invented words.
TARGETS = [1, 2, 1, 2]
FRAME_LABELS = [0, 1, 1, 2, 2, 0, 0, 1, 2, 2, 0]


def outcome(log_weights, mapping):
    """Publish intervals only for a complete target; do not fill missing evidence."""
    if log_weights is None:
        return {"status": "unresolved", "reason": "no emission evidence", "words": []}
    try:
        alignment = align_tokens(log_weights, TARGETS, frame_ms=FRAME_MS)
    except ValueError as error:
        return {"status": "unresolved", "reason": str(error), "words": []}
    timed = []
    for line in mapping["performedOccurrences"]:
        for display, identity in zip(display_words(TEXT), line["words"], strict=True):
            token = alignment["tokens"][len(timed)]
            timed.append({
                "text": display[2],
                "performedIndex": line["performedIndex"],
                "authorityWordId": identity["authorityWordId"],
                "occurrenceWordId": identity["occurrenceWordId"],
                "startMs": token["startMs"],
                "endMs": token["endMs"],
                "status": token["status"],
            })
    return {"status": "estimated", "words": timed}


def demo():
    original = {"kind": "original", "id": "original", "format": "plain",
                "language": "ar", "text": TEXT}
    mapping = build_lexical_occurrence_mapping(RECORDING, original, [0, 0])
    emissions = [[-.01 if token == label else -9.0 for token in range(3)]
                 for label in FRAME_LABELS]
    return {
        "synthetic": True,
        "note": "Constructed evidence only; no recognition or measured singing accuracy.",
        "complete": outcome(emissions, mapping),
        "missing": outcome(None, mapping),
        "incomplete": outcome(emissions[:3], mapping),
    }


if __name__ == "__main__":
    print(json.dumps(demo(), ensure_ascii=False, indent=2))
