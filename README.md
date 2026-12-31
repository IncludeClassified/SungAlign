# SungAlign

[![Alignment tests](https://github.com/IncludeClassified/SungAlign/actions/workflows/tests.yml/badge.svg)](https://github.com/IncludeClassified/SungAlign/actions/workflows/tests.yml)

**Give multilingual singing software a timing layer that knows when it does not know.**

For karaoke, accessibility, language learning and vocal-practice software, text alignment must distinguish repeated words, long sung vowels and actual acoustic boundaries. SungAlign lets a developer integrate their own acoustic emissions and review physical release evidence without coupling the application to a model vendor or claiming false precision.

A standalone, model-independent toolkit for aligning **known multilingual sung
text** to evidence from your own audio. It separates lexical identity, ordered
acoustic alignment and physical endpoint review so that a guessed word ending
is not silently promoted to independently verified timing.

SungAlign is a standalone extraction from the previously published StemWise PC alignment code (source commit `0ccf683c9cb60b6d1416b8382db28d5e211aade7`, verified standalone revision `f64c9542ebe4f4126099779cf011b2ef10907015`). It retains the original implementation attribution and MIT/Unicode notices; this dedicated repository has no full application snapshot, model weights, recordings, acquired media or lyric corpus.

**Measured:** 14 source and installed-wheel tests passed locally on Linux, including Arabic normalization, repeated performed words, strict contract validation and uncertain endpoint abstention; four synthetic scoring tests passed. These are implementation checks, not a claim of real-song accuracy.

## Related libraries

- [StemBus](https://github.com/IncludeClassified/StemBus): portable C++ multibus mixing and output primitives.
- [ElasticAudioDSP](https://github.com/IncludeClassified/ElasticAudioDSP): resampling and time/pitch processing.

## Quick start (Linux, Python 3.10+)

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
sungalign --help
python -m unittest discover -s tests -v
python bench/score_alignment.py --self-test
```

The core uses NumPy. The engine queries Linux available memory (including the
cgroup limit when present), so Linux is the supported host in this release.

### See repeated-word identity and abstention in action

After installing from this checkout, run:

```sh
python examples/two_refrains.py
```

This demo uses two constructed Arabic-script words in a phrase performed
twice, with synthetic CTC emission rows. The canonical word IDs are shared
across refrains; each performed word has a different occurrence ID and its
own estimated interval. Two additional calls deliberately omit emissions
or supply too few frames: both return `unresolved` and no word intervals.
This checks repeat identity and input completeness, not whether real audio
contains the expected words. There is no recording, model inference, or
accuracy claim.

### Align ordered tokens

Save the following **synthetic** request as `tokens.json`. Rows are finite
non-positive natural-log weights in blank/token vocabulary order; rows are normalized internally; token
IDs are numeric and already matched to a caller-supplied vocabulary. Here one
token is held for two frames and the next starts after a blank.

```json
{"frame_ms": 50, "blank": 0, "targets": [1, 2],
 "log_probs": [[-3,-0.1,-3],[-3,-0.1,-3],[-0.1,-3,-3],[-3,-3,-0.1],[-0.1,-3,-3]]}
```

```sh
sungalign align tokens.json
```

The output assigns each target an occurrence index and start/end in source
milliseconds, with a total complete-path log probability from the original PC
forward recursion and a best-path log probability from the standalone decoder.
All intervals are **estimated**. Consecutive equal target IDs require a blank
between them; a target is not omitted just because the decoder has insufficient
frames. There is no automatic musical or transcription validation. Input must
be bounded; split long windows explicitly and preserve their recording clocks.

### Preserve repeated and multilingual words

```json
{"video_id":"abcdefghijk","original":{"kind":"original","format":"plain","id":"original","language":"ar","text":"أمل جديد\nنور"},
 "source_indices":[0,1,0]}
```

Run `sungalign map words.json`. The 11-character identifier is an opaque
StemWise-compatible recording key in this format; the example is fictional.
No network lookup occurs. Stable authority word IDs and distinct performed
occurrence IDs come from the original PC implementation. UTF-16 display
ranges preserve the original text; they are not acoustic timestamps.

### Validate or inspect evidence

`sungalign validate-lyrics lyrics.json` accepts a request containing the
`lyrics` group and optional `duration_ms`. Include the lyric track's source metadata, such as `"source":{"name":"your supplied text"}`. It executes the public v2 PC contract.
See `contracts/song-enrichment-v2.schema.json`. Passing a schema/contract
does not establish that a lyric was sung.

`sungalign release release.json` accepts a short local window of co-timed
mono sample arrays `vocals` and `backing`, `sample_rate`, and millisecond
`vowel_start_ms`, `vowel_end_ms`, `release_guess_ms`. Optional
`origin_ms` establishes its source clock and `following_phone_ms` bounds the
search. It executes the original spectral extractor and terminal-vowel
decision. The result is an estimated endpoint or an explicit unresolved
result. The caller must independently establish the phone and voice identity;
a detected quiet interval is not word recognition.

## Scope and limits

This is a reusable alignment/validation core, not a standalone audio-to-lyrics
recognizer. It does not train, fetch or run neural acoustic models. Supply
trusted emissions or locally measured samples from an independently obtained
recognition/separation system and the intended word sequence. There is no
claim of universal song, language or genre accuracy. The synthetic tests
measure implementation invariants, not real-song accuracy. A properly licensed
independently annotated singing dataset is required for such a benchmark;
report word coverage, start and end errors, wrong-repeat selection and
abstention separately. Do not use this output as independent timing evidence
without reviewing the exact recording.

See [PROVENANCE.md](PROVENANCE.md) for the source extraction and third-party
data notices, and [LICENSE](LICENSE) for the first-party MIT license.
