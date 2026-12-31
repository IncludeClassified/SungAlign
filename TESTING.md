# Verification

Local verification on Linux x86-64 with Python 3.12.16, NumPy 2.3.5, setuptools
84.2.1 and pip 26.3. An offline wheel was built with
`python -m pip wheel --no-deps --no-build-isolation .`, installed in an isolated
venv sharing the already-installed NumPy dependency, and then tested through
the installed package and its `stemwise-align` console entry point.

- 13 unit tests passed from source and from the installed wheel: multilingual
  repeated word identity and UTF-16 spans, canonical Arabic equivalence,
  strict JSON and lyrics schema admission/refusal, CTC repeated targets,
  incomplete targets and stable normalized scores, ordered candidate choice,
  acoustic release/abstention, and four upstream IPA syntax test methods.
- The README's exact two JSON examples succeeded through the installed CLI.
  The synthetic aligned token intervals were 0–100 and 150–200 ms.
- The valid synthetic lyrics group with source metadata returned valid; a
  missing source was rejected. A synthetic voiced exit at 1100 ms returned
  an estimated 1116 ms, while competing or truncated evidence abstained.
- The inherited four-case metric self-test passed. This tests the scorer,
  not a neural model.
- The built wheel and source distribution contain the Unicode License V3
  and the pinned contract JSON files. The source archive includes tests.
- No neural model download or inference, network acquisition, private
  recording/campaign, Android build or real-song accuracy test was run.
  The predecessor revision passed hosted GitHub Actions; this renamed package has its own workflow.

The normal install command resolves NumPy from the package index; for an
offline repeat, supply the already downloaded NumPy and setuptools wheels
rather than enabling internet access during model evaluation.
