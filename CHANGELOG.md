# Changelog

All notable changes to the Timit-to-Maeda / synthSYL toolkit are
documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/) and the project adheres
to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed
- **Without-hold terminal timing** — the silent geometry-only holds at
  word ends (`BlockInfo(kind="decay", pre_amp=0)`: envelope amplitude
  exactly zero, `T_cons` steps at the word-end reduced target) are now
  removed by default via the new module constant `GEOMETRY_HOLDS` in
  `synthSYL/trajectory.py` (default `False`).  These blocks carried no
  phonetic content — their amplitude is zero — they only preserved the
  upstream trajectory-length bookkeeping.  Measured on `dad` /
  `dad bad` (T=16, Tvoy=0, Tcons=16): 113 → 97 and 210 → 178 frames.
  Unaffected: the vowel nucleus plateau (`T_voy`), consonant closures,
  audible decay/attack plateaus (`pre_amp > 0.01`) and pause arcs (the
  latter are motion, not holds).  Set `GEOMETRY_HOLDS = True` to
  restore the upstream timing bit-for-bit; the frozen validation
  corpus and the full test suite (179 tests) pass in both states.
  Documented in `docs/manual.tex` (§ Temporal conventions).

## [1.1.0] — 2026-10-16

Prepared from the `synthSYL2` lineage (internal refactor v16.0.0,
`vlam` 3.2.0). **Numerical outputs are bitwise identical to v1.0.0** on
the frozen validation corpus: 15 canonical test cases + the first 12
blocks of `timit_ready.txt` (`Pval` and `envelope` compared with
`atol=0`; WAV files compared sample-by-sample in float — 27/27 npz and
12/12 WAV identical, ~700 s of audio, the full frozen corpus).

### Fixed
- **AUD-003** — LipProtrusion/LipHeight convention frozen in a single
  constant `MAEDA_PARAM_ORDER` (`synthSYL/constants.py`); the plot
  labels in `batch.py` (`MAEDA_LABELS`) had LP/LH swapped relative to
  the data columns and are now derived from the canonical order. A
  regression test asserts that a rounded vowel (/u/) yields a high
  LipProtrusion at index 4.
- **AUD-001** — test suite repaired and made executable: imports now use
  the real package name `synthSYL` (the v1.0.0 suite imported a
  pre-release name and could not be collected); `parse_input` results
  are consumed through the typed `ParseResult` API; the invalid
  `PolarTarget(params_actifs=...)` constructor call fixed. The
  "identity vs. monolithic plugin" tests were removed together with the
  plugin (its guarantees are covered by the frozen reference corpus).
- **AUD-004** — English /h/ is no longer falsely transcribed as /f/: the
  `HH` mapping is removed from `ARPABET_TO_SIMPLE` and the absence of an
  articulatory target for the glottal fricative is documented
  (`UNMAPPED_ARPABET`). This changes adapter output for English text
  containing /h/ only; the synthesis pipeline itself is unchanged.
- **AUD-006** — the `--T` and `--pause_duration_factor` CLI options of
  `python -m synthSYL.batch` verifiably reach the pipeline (unit tests
  assert different outputs for different values).
- **AUD-012** — `--ffmpeg` defaults to `ffmpeg` (resolved via `PATH`)
  with an explicit error message when not found (already correct in the
  synthSYL2 lineage; now covered by a test and documented for Windows).

### Added
- **AUD-016** — every `params_XXXX.npz` written by `synthSYL.batch`
  now includes a `meta` key (JSON string: npz format, package version,
  `T`, duration factors, canonical parameter order, creation date,
  short git commit). The pre-existing `Pval`/`envelope` keys are
  unchanged and `meta` is optional for readers (v1.0.0 files remain
  readable).
- New contract test module (`tests/test_contract.py`): npz data
  contract (keys, shapes, dtypes, finiteness, `meta`), semantic
  LipP/LipH index test, `vlam.synthwordfen` audio smoke test (duration
  = N×200 samples, finite, non-silent), CLI default checks, repository
  hygiene scan (AUD-009).
- Didactic manual in US English: `docs/manual.tex` → `docs/manual.pdf`
  (18 pages: model, architecture with TikZ diagram, installation, four
  tutorials, API/CLI reference, notation coverage table,
  troubleshooting, reproducibility).
- HTML demos with video and a sound-scrubbing slider:
  `docs/demos/index.html` (+ shipped small MP4/WAV media, regeneration
  instructions in `docs/demos/README.md`).
- `examples/` with five annotated inputs and expected commands;
  packaging metadata (`pyproject.toml`, name `synthSYL` — brand casing)
  and a complete `requirements.txt` including `nltk` (**AUD-018**).

### Changed
- **AUD-008/011** — boundary validation at every stage boundary:
  `scripts/batch_synthesize.py` validates keys, shapes and finiteness
  of `Pval`/`envelope` before synthesizing; `scripts/VLAMvidmaker.py`
  rejects missing keys, wrong shapes and NaN/inf with explicit messages
  (previously NaN values were silently replaced by zeros). Invalid
  inputs now fail loudly instead of producing corrupted output — valid
  inputs are unaffected (bitwise-identical WAVs on the corpus).
- **AUD-009** — no trace of the pre-v1.0.0 generation remains in the
  shipped sources: the old monolithic package name in docstrings/usage
  lines replaced by `synthSYL`; `verify_identity.py` (a migration-era
  script referencing `upload/` and `/home/z` paths) removed — its role
  is fulfilled by the test suite and the frozen reference corpus.
- Package `__version__` is now `1.1.0` (was the internal `16.0.0`);
  historical internal lineage numbers remain in this changelog.
- Comments and docstrings fully in US English (the lineage was already
  English; two French term citations in `gesture.py` translated, e.g.
  "voyelle de début" → "initial vowel").
- `vlam.py`: `np.fix` → `np.trunc` (identical round-toward-zero
  semantics, removes NumPy 2.x deprecation warnings; WAV identity
  verified on the corpus).

### Removed
- **AUD-014** — dead code: `synthSYL/polar.py` (an unimported duplicate
  of `projection.py`); the ghost options `use_sigmoid_pause` and
  `sigmoid_steepness` (accepted but never used) removed from
  `panphon_pipeline()` and `build_global_pval()`; the migration-era
  `ARCHITECTURE.md` superseded by the manual (module map preserved
  there).

### Compatibility (v1.0.0 → v1.1.0)
- `from synthSYL import panphon_pipeline` and
  `python -m synthSYL.batch` work unchanged.
- `.npz` contract unchanged (`Pval` (N,7) float64, `envelope`
  (N×200,) float64); WAV 16-bit 20 kHz; video 25 fps with audio.
- The only observable behaviour changes are on **invalid inputs**
  (explicit errors instead of silent repair) and on English text
  containing /h/ (dropped instead of replaced by /f/) — both
  deliberate, documented above.

## [1.0.0] — 2026-08-01

Initial tagged release on GitHub (historical state, unchanged) — commit
`339bba2` ("Update README.md — Some errors corrected").
