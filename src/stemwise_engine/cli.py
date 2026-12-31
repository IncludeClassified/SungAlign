"""Offline commands for ordered CTC alignment, Unicode mapping and release evidence."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from .common import parse_strict_json_bytes
from .decoder import align_tokens
from .lyrics_tokenization import display_words
from .lyrics_normalize import physical_lines
from .lyrics_alignment import build_lexical_occurrence_mapping, lexical_mapping_identity
from .song_enrichment_v2 import validate_lyrics
from .vocal_release_transition import extract, decide


def read_json(path):
    with Path(path).open("rb") as f:
        raw = f.read(16*1024*1024+1)
    if len(raw) > 16*1024*1024:
        raise ValueError("input exceeds 16 MiB")
    return parse_strict_json_bytes(raw)


def main(argv=None):
    p = argparse.ArgumentParser(prog="sungalign", description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("align", "align caller-supplied frame log probabilities"),
        ("map", "map exact UTF-16 text spans and repeated occurrences"),
        ("validate-lyrics", "validate the actual StemWise v2 lyrics contract"),
        ("release", "measure a locally identified terminal vowel from co-timed sample arrays"),
    ]:
        c = sub.add_parser(name, help=help_text)
        c.add_argument("input", help="local UTF-8 JSON file")
    args = p.parse_args(argv)
    try:
        value = read_json(args.input)
        if args.command == "align":
            result = align_tokens(value["log_probs"], value["targets"], frame_ms=value["frame_ms"],
                                  blank=value.get("blank",0), origin_ms=value.get("origin_ms",0))
        elif args.command == "map":
            original = value["original"]
            mapping = build_lexical_occurrence_mapping(value["video_id"], original, value["source_indices"])
            result = {"mapping":mapping, "identity":lexical_mapping_identity(mapping),
                      "displayWords":[display_words(line) for line in physical_lines(original["text"])]}
        elif args.command == "validate-lyrics":
            validate_lyrics(value["lyrics"], duration_ms=value.get("duration_ms"))
            result = {"valid":True}
        else:
            rate = value["sample_rate"]
            if type(rate) is not int or not 8000 <= rate <= 48000 or len(value["vocals"]) > rate*12:
                raise ValueError("release input must be a local window no longer than 12 seconds at 8–48 kHz")
            f = extract(value["vocals"], value["backing"], rate, value.get("origin_ms",0))
            r = decide(f, value["vowel_start_ms"], value["vowel_end_ms"], value["release_guess_ms"],
                       following_phone_ms=value.get("following_phone_ms"))
            result = {"endMs":r,"status":"estimated" if r is not None else "unresolved"}
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        return 0
    except (KeyError, TypeError, ValueError, OSError) as error:
        print(f"sungalign: {type(error).__name__}: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
