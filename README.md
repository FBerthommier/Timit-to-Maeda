# Timit-to-Maeda — synthSYL articulatory synthesis toolkit

**Status: v1.1.0** · MIT license · Python ≥ 3.9

synthSYL converts phonetic text into articulatory speech: it maps a
phonological input to smooth trajectories of the seven Maeda
articulatory parameters, synthesizes a 20 kHz waveform with the VLAM
acoustic model, and renders an animated sagittal view of the vocal
tract. Every output frame has an explicit geometric interpretation —
jaw, tongue, lips and larynx positions — which makes the toolkit a
didactic instrument for studying coarticulation, syllable structure and
gestural planning as much as a synthesizer.

```mermaid
flowchart LR
    A["Phonetic text<br/>(synthSYL notation)"] -->|synthSYL.batch| B["params_XXXX.npz<br/>Pval (N,7) · envelope (N×200,) · meta"]
    B -->|scripts/batch_synthesize.py| C["synth_XXXX.wav<br/>16-bit PCM 20 kHz"]
    B -->|scripts/VLAMvidmaker.py| D["vlc_XXXX_25fps_dubbed.mp4"]
    C -.dub.-> D
```

## Quick start (3 commands)

```bash
python -m synthSYL.batch examples/phrases.txt --output_dir maeda_params --T 16
python scripts/batch_synthesize.py maeda_params --output_dir synth_wavs
python scripts/VLAMvidmaker.py --params-dir maeda_params --audio-dir synth_wavs --out-dir videos --ffmpeg ffmpeg
```

In Python:

```python
from synthSYL import panphon_pipeline
result = panphon_pipeline("ba di gu")          # PipelineResult
print(result.Pval.shape, result.envelope.shape)  # (80, 7) (16000,)
```

Ready-made outputs (video + audio with a browser player and a
sound-scrubbing slider): open **`docs/demos/index.html`**.

## The seven Maeda parameters

Canonical order defined once in `synthSYL/constants.py`
(`MAEDA_PARAM_ORDER`) — index 4 is always LipProtrusion, index 5 always
LipHeight. No column swap is ever needed by callers.

| Index | Parameter      | Short | Role                            |
|------:|----------------|-------|---------------------------------|
| 0     | Jaw            | J     | jaw opening                     |
| 1     | TongueBody     | B     | tongue body front/back position |
| 2     | TongueDorsum   | D     | tongue dorsum height            |
| 3     | TongueTip      | T     | tongue tip position             |
| 4     | LipProtrusion  | LP    | lip protrusion / rounding       |
| 5     | LipHeight      | LH    | vertical lip opening            |
| 6     | LarynxHeight   | Hy    | larynx height                   |

The projection from a polar target `(ρ, θ)` to the seven parameters is
`P_i = CO[i,1] + ρ·CO[i,0]·cos(CO[i,2] − θ)`; one Maeda step lasts
10 ms (100 Hz), i.e. 200 audio samples at 20 kHz. The full model,
notation and conventions are documented in the **manual**:
[`docs/manual.pdf`](docs/manual.pdf) (source: `docs/manual.tex`).

## Installation

```bash
git clone https://github.com/FBerthommier/Timit-to-Maeda.git
cd Timit-to-Maeda
pip install -e .          # or: pip install -r requirements.txt
```

Dependencies: `numpy`, `scipy`, `nltk` (English input via the CMU
dictionary), `matplotlib` (plots/video), `opencv-python` (video),
`pytest` (tests). Optional: `sounddevice` (playback), `librosa`
(spectrograms).

**FFmpeg (Windows pitfall).** Stage 3 needs FFmpeg, which is not shipped
with Windows and has no official installer. Download a static build
([gyan.dev](https://www.gyan.dev/ffmpeg/builds/) or
[BtbN](https://github.com/BtbN/FFmpeg-Builds/releases)), extract it
(e.g. to `P:\ffmpeg\`), then either add its `bin` folder to `PATH` or
pass the full path: `--ffmpeg P:/ffmpeg/bin/ffmpeg.exe`. The default
`--ffmpeg ffmpeg` resolves through `PATH` and prints an explicit error
when not found.

## Repository structure

```
synthSYL/          text → Maeda parameters (parsing, phonology, gestures,
                   trajectory, envelope, pipeline, adapters, polar display)
vlam.py            single-file VLAM synthesizer (geometry, acoustics, LPC)
scripts/           batch_synthesize.py (→ WAV), VLAMvidmaker.py (→ MP4)
tests/             pytest suite (regression + data-contract + smoke tests)
docs/              manual.tex / manual.pdf, demos/ (HTML player + media)
examples/          5 example inputs with expected commands
timit_ready.txt    92-block TIMIT-style corpus for batch experiments
```

## Tests

The v1.0.0 test suite shipped broken (it imported the package under a
pre-release name and could not be collected — AUD-001). v1.1.0 repairs
it and extends it: **179 tests pass**.

```bash
python -m pytest tests/          # 179 passed
```

Coverage: constants (incl. the canonical parameter order), phonology,
parsing, gestures, trajectories, envelopes, end-to-end pipeline
determinism, the `.npz` data contract (keys, shapes, finiteness, `meta`
group), the semantic LipProtrusion/LipHeight convention, a
`vlam.synthwordfen` audio smoke test, CLI defaults, and repository
hygiene.

## v1.0.0 vs v1.1.0

v1.0.0 is the historical GitHub state (commit `339bba2`), tagged as-is.
v1.1.0 is the present release: tests repaired, the LipP/LipH convention
frozen in a single constant with the plot-label bug fixed, the `/h/ → /f/`
transcription bug removed, boundary validation with explicit errors on
`.npz` inputs, `meta` metadata in every generated `.npz`, dead code
removed, US-English documentation with a full didactic manual and HTML
demos. **Numerical outputs are bitwise identical to v1.0.0** on the
frozen validation corpus (parameters, envelopes and WAV samples).
Details: [`CHANGELOG.md`](CHANGELOG.md).

## License and credits

MIT license, copyright 2024–2026 synthSYL contributors — see
[`LICENSE`](LICENSE).

* **Shinji Maeda** — articulatory model (seven-parameter decomposition).
* **GIPSA-Lab** (Université Grenoble Alpes / CNRS) — VLAM model:
  vocal-tract geometry, acoustics, and the display legacy.
* **PanPhon** (David R. Mortensen) — phonological feature database.
* **NLTK / CMU dictionary** — English grapheme-to-phoneme conversion.
