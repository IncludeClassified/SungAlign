# Source and dependency provenance

First-party source was extracted from the existing public StemWise-Source
commit 0ccf683 (MIT), from `PC side/stemwise-playlist-builder/src`.

Unmodified copied modules: `lyrics_tokenization.py`, `lyrics_unicode.py`,
`lyrics_normalize.py`, `lyric_comparison.py`, `ctc_numerics.py`,
`vocal_release_transition.py`, `contract.py`, `song_enrichment_v2.py`,
`enrichment_constants.py`, and `ipa_validation.py`. The Unicode table
is generated from pinned Unicode data; its machine-readable provenance
appears in `contracts/lyrics-unicode-18.json`. The associated Unicode
data notice is in `licenses/UNICODE.txt`; the table is a modified/generated
classification subset, not the original Unicode distribution.

Selective verbatim function/class extraction removes unrelated account,
download, model runtime and publication workflow dependencies from
`common.py`, `analysis_resources.py`, `acoustic_inputs.py`,
`lyrics_alignment.py`, and `alignment_phases.py`. The standalone
`decoder.py`, `cli.py` and synthetic adapter tests are new. The decoder
uses the original PC forward recursion, but its best-path backtrace is new;
it is not the original Torch/Torchaudio inference pipeline. The original
engine's stable occurrence mapping, spectral release, lexical normalization and
v2 validation are retained rather than emulated. The package name keeps the
engine namespace used by these modules. No private source was imported.

The two contract JSON files are copied from public `StemWise/contracts/enrichment`.
The scoring harness and four synthetic metric checks were copied from
`public-bench`; those fixtures contain constructed text and intervals, not
audio or real model predictions. No private fixture, model artifact, audio
or real lyric text is part of this release. The original IPA syntax tests
are copied from `Test suite/pc/unit/test_ipa_validation.py`.

Runtime dependency: NumPy (BSD-3-Clause), installed by pip rather than
vendored. Build dependency: setuptools (MIT), installed by pip. Consult their
published license notices for the installed versions. Python is separately
licensed by the Python Software Foundation. No model licenses or weights
are bundled because no acoustic model is distributed.
