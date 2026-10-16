# HTML demos — how they were produced and how to regenerate them

`index.html` presents three end-to-end examples (video + audio scrubbing
slider). The media files in `media/` are intentionally shipped with the
repository (small, listed here); all other generated artifacts are
excluded by `.gitignore`.

| Demo | Input (synthSYL notation) | Files |
|------|---------------------------|-------|
| 1 — three CV syllables | `ba di gu` | `media/demo1_ba_di_gu.mp4`, `media/demo1_ba_di_gu.wav` |
| 2 — TIMIT-style sentence | `zis.waz.izi.fOr.as` | `media/demo2_timit_sentence.mp4`, `media/demo2_timit_sentence.wav` |
| 3 — English via CMU adapter | "This is a small articulatory demonstration" → `zis iz a smOl artikjalatOri dèmanstréSan` | `media/demo3_english.mp4`, `media/demo3_english.wav` |

## Regeneration commands

Run from the repository root (block indices 1/2/3 keep the file names
distinct):

```bash
# 1. Text → Maeda parameters (.npz, with v1.1.0 meta group)
python -m synthSYL.batch examples/phrases.txt --output_dir maeda_params --T 16

# 2. Parameters → audio (16-bit PCM WAV, 20 kHz)
python scripts/batch_synthesize.py maeda_params --output_dir synth_wavs

# 3. Parameters + audio → sagittal video, 25 fps, dubbed (H.264/AAC)
python scripts/VLAMvidmaker.py \
    --params-dir maeda_params --audio-dir synth_wavs --out-dir videos \
    --ffmpeg ffmpeg          # or a full path, e.g. P:/ffmpeg/ffmpeg.exe on Windows
```

Demo 3 first converts English text with
`python -m synthSYL.panphon_adapter input.txt output.txt`
(NLTK + CMU dictionary required; see the manual, chapter 5).

The shipped media were produced with exactly these commands, then renamed
from `vlc_XXXX_25fps_dubbed.mp4` / `synth_XXXX.wav` to the names above.
