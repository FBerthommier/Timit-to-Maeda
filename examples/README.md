# Examples

`phrases.txt` holds five example inputs in synthSYL notation
(`index: text`), from the simplest to the most realistic:

| # | Input | What it demonstrates |
|---|-------|----------------------|
| 1 | `ba di gu` | Three CV syllables — labial /b/, coronal /d/, dorsal /g/. The canonical "5 minutes" first example. |
| 2 | `zis.waz.izi.fOr.as` | An English sentence in simplified notation (TIMIT style, as in `timit_ready.txt`): fricatives + inter-word pauses. |
| 3 | `zis iz a smOl artikjalatOri dèmanstréSan` | Output of `synthSYL.panphon_adapter` for "This is a small articulatory demonstration" (NLTK/CMU). |
| 4 | `pra kli \| pstra` | Binary and ternary consonant clusters, separated by a long pause. |
| 5 | `bab.did.guk` | Explicit syllable dots and word-final consonants. |

## Expected commands (run from the repository root)

```bash
# Step 1 — text → Maeda parameters (.npz with Pval, envelope, meta)
python -m synthSYL.batch examples/phrases.txt --output_dir maeda_params --T 16

# Step 2 — parameters → audio (16-bit PCM WAV, 20 kHz)
python scripts/batch_synthesize.py maeda_params --output_dir synth_wavs

# Step 3 — parameters + audio → sagittal-contour video (25 fps, dubbed)
python scripts/VLAMvidmaker.py --params-dir maeda_params \
    --audio-dir synth_wavs --out-dir videos --ffmpeg ffmpeg
```

Expected results:

- `maeda_params/params_0001.npz … params_0005.npz` — `Pval` (N, 7)
  float64, `envelope` (N×200,) float64, `meta` (JSON string);
- `synth_wavs/synth_0001.wav … synth_0005.wav` — 20 kHz mono 16-bit;
- `videos/vlc_0001_25fps_dubbed.mp4 …` — 600×400 H.264 with AAC audio.

Ready-made outputs for inputs 1–3 (video + WAV) are shipped in
`docs/demos/` with a browser player and a sound-scrubbing slider — open
`docs/demos/index.html`.

## Python one-liner

```python
from synthSYL import panphon_pipeline
result = panphon_pipeline("ba di gu")       # PipelineResult
print(result.Pval.shape, result.envelope.shape)   # (N, 7) (N*200,)
```

The full 92-block TIMIT-style corpus used for batch experiments is
`timit_ready.txt` at the repository root (format: `index: | phrase | phrase | …`).
