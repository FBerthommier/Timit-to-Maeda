================================================================================
                       ARTICULATORY SPEECH SYNTHESIS PIPELINE
================================================================================

Two-stage pipeline: phonetic text -> Maeda parameters -> audio + video.

  Root directory/      vlam-dependent modules (this README, part 1)
    +-- vlam.py              Maeda articulatory synthesizer (single file)
    +-- batch_synthesize.py  params_*.npz -> synth_XXXX.wav
    +-- VLAMvidmaker.py      params_*.npz + synth_XXXX.wav -> video
    +-- LICENSE              MIT
    +-- README.txt           This file
    |
    +-- synthSYL/            PanPhon pipeline (see part 2 below)
          +-- synthSYL/      The synthSYL v16 package
          +-- LICENSE
          +-- README.txt (synthSYL-specific)


================================================================================
PART 1 -- vlam MODULES (root directory)
================================================================================

Single-file Python module for articulatory speech synthesis based on the
Maeda model (VLAM, GIPSA-Lab). Bundles: configuration, vocal-tract
geometry, acoustics, glottal source, envelopes, frame-by-frame synthesis,
optional visualization.

Version: 3.2.0  |  License: MIT  |  Origin: refactor of synthSYL.py (GIPSA-Lab)

--------------------------------------------------------------------------------
Pipeline overview
--------------------------------------------------------------------------------

  Stage 1 (synthSYL/)              Stage 2 (root)                    Stage 3 (root)
  ------------------              ----------------------            ---------------------
  python -m synthSYL.batch   ->   batch_synthesize.py     ->        VLAMvidmaker.py
  (text -> Maeda params)          (params -> WAV)                  (params + WAV -> video)
        |                                |                                |
        v                                v                                v
  maeda_params/params_XXXX.npz   synth_wavs/synth_XXXX.wav          videos/vlc_XXXX_25fps_dubbed.mp4

  | Stage | Command | Output |
  |-------|---------|--------|
  | 1. Text -> params | python -m synthSYL.batch input.txt --pause_duration_factor 25.0 --T 16 --plot --verbose | maeda_params/params_XXXX.npz |
  | 2. Params -> WAV  | python batch_synthesize.py maeda_params/ --output_dir synth_wavs | synth_wavs/synth_XXXX.wav |
  | 3. -> video       | python VLAMvidmaker.py --params-dir maeda_params --audio-dir synth_wavs --out-dir videos --ffmpeg P:/ffmpeg/ffmpeg.exe | videos/vlc_XXXX_25fps_dubbed.mp4 |

  Note: stage 1 belongs to the synthSYL package (subdirectory synthSYL/).
  If you already have params_*.npz files, skip it and start at stage 2.

--------------------------------------------------------------------------------
Installation
--------------------------------------------------------------------------------

Python dependencies:

  pip install numpy scipy matplotlib opencv-python
  # Optional:
  pip install sounddevice   # for vlam.play_signal
  pip install librosa       # for vlam.plot_spectrogram

Minimum versions: numpy >= 1.21, scipy >= 1.7, matplotlib >= 3.4,
opencv-python >= 4.5.

ffmpeg (required for stage 3 audio dubbing):

  - Linux / macOS:
      sudo apt install ffmpeg   # or: brew install ffmpeg
      Default --ffmpeg ffmpeg flag resolves it via $PATH.

  - Windows: ffmpeg is NOT shipped with Windows and has no official
    installer. You must:
      1. Download from https://www.gyan.dev/ffmpeg/builds/ or
         https://github.com/BtbN/FFmpeg-Builds/releases
      2. Extract to e.g. P:\ffmpeg\ (executable at P:\ffmpeg\bin\ffmpeg.exe)
      3. Either pass full path:  --ffmpeg P:/ffmpeg/bin/ffmpeg.exe
         OR add P:\ffmpeg\bin to PATH so you can omit the flag.

    Pitfall: default flag value 'ffmpeg' will NOT be found on a fresh
    Windows install unless ffmpeg\bin is in PATH.

--------------------------------------------------------------------------------
Stage 1 -- Text -> Maeda parameters (synthSYL/ subdirectory)
--------------------------------------------------------------------------------

  python -m synthSYL.batch input.txt \
      --pause_duration_factor 25.0 \
      --T 16 \
      --plot \
      --verbose

  | Option | Meaning |
  |--------|---------|
  | input.txt | One sentence per line; each -> sequence of Maeda frames. |
  | --pause_duration_factor 25.0 | Pause multiplier. 25.0 = didactic; 5.0 = natural. |
  | --T 16 | Maeda duration factor. 1 frame = T*fs*T_s = 16*20000*0.01 = 3.2 s. |
  | --plot | Interactive plots (params + formants). |
  | --verbose | Verbose console. |

  Output (maeda_params/params_XXXX.npz): Pval (T,7) + envelope (N,).

  See PART 2 below for the synthSYL package internals.

--------------------------------------------------------------------------------
Stage 2 -- Parameters -> WAV (batch_synthesize.py)
--------------------------------------------------------------------------------

  python batch_synthesize.py maeda_params/ --output_dir synth_wavs

  | Option | Default | Meaning |
  |--------|---------|---------|
  | input_dir (positional) | -- | Directory with params_*.npz. |
  | --output_dir | wav_output | Output dir for synth_XXXX.wav. |
  | --dur | 16 | Duration factor for vlam.synthwordfen. Match --T. |
  | --valrect | 0.75 | VLAM soft-rectification (avoids formant blow-ups). |
  | --cf0 | 1 | F0 scale. 1 = adult male; 2 = female/child. |
  | --word | "O V F" | Dummy phonological tokens (onset/vowel/offset). |

  Output: 16-bit PCM, 20 kHz mono WAV.

--------------------------------------------------------------------------------
Stage 3 -- Parameters + WAV -> video (VLAMvidmaker.py)
--------------------------------------------------------------------------------

  # Windows:
  python VLAMvidmaker.py --params-dir maeda_params --audio-dir synth_wavs \
      --out-dir videos --ffmpeg P:/ffmpeg/ffmpeg.exe

  # Linux / macOS:
  python VLAMvidmaker.py --params-dir maeda_params --audio-dir synth_wavs --out-dir videos

  | Option | Default | Meaning |
  |--------|---------|---------|
  | --params-dir | maeda_params | Input params_XXXX.npz directory. |
  | --audio-dir | synth_wavs | Input synth_XXXX.wav directory. |
  | --out-dir | videos | Output dir (created if missing). |
  | --fs-in | 100.0 | Input frame rate of Pval (Hz). 100 Hz = 1 frame / 10 ms. |
  | --fs-out | 100.0 | Output frame rate of raw .avi (fps). |
  | --valrect | 0.75 | VLAM soft-rectification (unused in geometry path). |
  | --gui-len | 195 | Vocal-tract length (mm). 195 = adult male. |
  | --ffmpeg | ffmpeg | ffmpeg executable. Windows: full path required. |
  | --limit N | unset | Process only first N files (smoke test). |
  | --no-dub | off | Skip 25 fps + audio dubbing. Raw .avi only. |
  | --fig-size W H | 6.0 4.0 | Figure size in inches @ 100 dpi -> pixels. Default 600x400. --fig-size 10 4 = legacy 1000x400. |

  Per-file outputs (in --out-dir):

  | File | When | Content |
  |------|------|---------|
  | vlc_XXXX.avi | Always | Raw XVID @ --fs-out fps, no audio, 600x400 px default. |
  | vlc_XXXX_25fps.mp4 | If --no-dub is off | Resampled to 25 fps, no audio. |
  | vlc_XXXX_25fps_dubbed.mp4 | If --no-dub off AND synth_XXXX.wav exists | FINAL: 25 fps + audio. |

  Performance: VLAMvidmaker calls vlam.compute_vlam_geometry directly
  (geometry only), bypassing Newton-Raphson formant search. ~10x faster
  per frame than vlam.evaluate_frame.

--------------------------------------------------------------------------------
Quick start (full pipeline)
--------------------------------------------------------------------------------

  # 0. Install Python deps
  pip install numpy scipy matplotlib opencv-python

  # 1. Text -> params (synthSYL/ package)
  python -m synthSYL.batch input.txt --pause_duration_factor 25.0 --T 16 --plot --verbose

  # 2. Params -> WAV
  python batch_synthesize.py maeda_params/ --output_dir synth_wavs

  # 3. Params + WAV -> dubbed video
  python VLAMvidmaker.py --params-dir maeda_params --audio-dir synth_wavs --out-dir videos
  # (Windows: add --ffmpeg P:/ffmpeg/bin/ffmpeg.exe)

  Final videos: videos/vlc_*_25fps_dubbed.mp4

--------------------------------------------------------------------------------
Smoke test (no synthSYL, no ffmpeg)
--------------------------------------------------------------------------------

  python batch_synthesize.py maeda_params/ --output_dir synth_wavs
  python VLAMvidmaker.py --params-dir maeda_params --out-dir videos --no-dub --limit 1

  Produces synth_0001.wav + videos/vlc_0001.avi (raw, no audio, 600x400).

--------------------------------------------------------------------------------
Maeda parameters (canonical order, no caller-side swap)
--------------------------------------------------------------------------------

  | Idx | Symbol | Description |
  |-----|--------|-------------|
  | 0 | J  | Jaw opening |
  | 1 | B  | Tongue body position |
  | 2 | D  | Tongue dorsum height |
  | 3 | T  | Tongue tip position |
  | 4 | LP | Lip protrusion/rounding |
  | 5 | LH | Vertical lip opening |
  | 6 | Hy | Larynx height |

  No swap needed: the conversion to internal vlam2009NN order
  (idx 4 = LH, idx 5 = LP) is automatic in compute_vlam_geometry.

--------------------------------------------------------------------------------
Migration from legacy synthSYL API
--------------------------------------------------------------------------------

  | Legacy (synthSYL) | New (vlam) |
  |-------------------|------------|
  | synthSYL.initVLAMLength(np.zeros(7), 195) | vlam.VlamState.initial(195) |
  | synthSYL.freqevalNN(Ap, gui, valrect) | vlam.evaluate_frame(state, Ap, valrect, config) |
  | synthSYL.synthwordfen(gui, Pval, ...) | vlam.synthwordfen(state, Pval, ...) |
  | synthSYL.play = lambda x: None | vlam.SynthConfig(play_audio=False) |
  | synthSYL.showgui(gui) | vlam.plot_vocal_tract(state, ax=...) |


================================================================================
PART 2 -- synthSYL PACKAGE (synthSYL/ subdirectory)
================================================================================

synthSYL v16 -- Articulatory speech synthesis from PanPhon features to
Maeda trajectories.

A modular Python package implementing the unified gestural architecture
for articulatory speech synthesis, based on the PanPhon phonological
feature system and the Maeda articulatory model.

Copyright (c) 2024-2026 synthSYL contributors -- MIT.

--------------------------------------------------------------------------------
Overview
--------------------------------------------------------------------------------

Given a phonetic input string in synthSYL notation, the package produces:

  - Pval     -- continuous polar trajectory (N x 7): articulatory params over time
  - Envelope -- temporal amplitude envelope modulating the trajectory
  - Maeda    -- 7 articulatory params (Jaw, Body, Dorsum, Tip, Lip Prot,
                Lip Aperture, Hyoid) projected from polar space

Pipeline (6 stages):

  Parsing -> Phonological analysis -> Polar coordinates
      |                                  |
      v                                  v
  Envelope <- Gestural planning <- Polar targets
      |
      v
  Maeda projection

--------------------------------------------------------------------------------
Installation
--------------------------------------------------------------------------------

  git clone https://github.com/<your-org>/synthSYL.git
  cd synthSYL
  pip install numpy
  # Optional:
  pip install nltk && python -c "import nltk; nltk.download('cmudict')"  # English input
  pip install scipy matplotlib   # smoothed output, polar display

Python 3.9+ (compatible with 3.9 through 3.12+).

--------------------------------------------------------------------------------
Quick start
--------------------------------------------------------------------------------

Basic:

  from synthSYL import panphon_pipeline
  result = panphon_pipeline("ba di gu")
  print(result.Pval.shape)    # (N, 7)
  print(result.envelope.shape) # (M,)

With parameters:

  result = panphon_pipeline(
      "ba di gu",
      T=5, nu=-1, K=1000,
      vowel_duration_factor=1.2,
      consonant_duration_factor=0.8,
      use_sigmoid_pause=True,
  )

Pauses (space = short, | = long):

  result = panphon_pipeline("ba | da gu")

Maeda projection:

  from synthSYL.projection import compute_P
  from synthSYL.constants import MAEDA_NAMES
  maeda = compute_P(rho=0.9, theta=5 * 3.14159 / 3)

English text input:

  from synthSYL.panphon_adapter import english_to_synthSYL
  result = panphon_pipeline(english_to_synthSYL("hello world"))

Batch CLI:

  python -m synthSYL.batch input.txt output_dir/ --T 5 --plot
  python -m synthSYL.panphon_adapter input.txt output.txt
  python -m synthSYL.timit_adapter input.txt output.txt

Polar display:

  from synthSYL.polar_display import display_polar
  display_polar()

--------------------------------------------------------------------------------
Package structure
--------------------------------------------------------------------------------

  synthSYL/
  +-- __init__.py            Public API: panphon_pipeline, types, constants
  +-- constants.py           Named constants (theta, rho, Maeda CO matrix)
  +-- types.py               Dataclasses (PolarTarget, GestureNode, ...)
  +-- phonology.py           PanPhon DB, classification, polar mapping
  +-- projection.py          Maeda projection (compute_P, arc_B, sigmoid)
  +-- polar.py               Legacy polar projection (compat)
  +-- parsing.py             Input text analysis -> ParseResult
  +-- gesture.py             Gestural node & anchor construction
  +-- trajectory.py          Global continuous polar trajectory (Pval)
  +-- envelope.py            Amplitude envelope construction
  +-- pipeline.py            Main pipeline orchestrator
  +-- batch.py               Batch processing & CLI entry point
  +-- panphon_adapter.py     English -> synthSYL converter
  +-- timit_adapter.py       TIMIT block grouping & dot insertion
  +-- polar_display.py       Polar coordinate visualisation

  Module               Lines  Role
  -------------------  -----  ------------------------------------------
  phonology.py           601  PanPhon feature DB, IPA tables, polar mapping
  polar_display.py       544  Polar visualisation of phoneme targets
  trajectory.py          521  Continuous polar trajectory (Pval)
  gesture.py             451  Gestural nodes & anchors (19 helpers)
  envelope.py            364  Amplitude envelope (tokens, transitions)
  types.py               391  8 dataclasses with dict-style access
  parsing.py             348  Input analysis, syllable boundaries
  panphon_adapter.py     280  English -> ARPAbet -> synthSYL
  batch.py               198  Batch CLI
  timit_adapter.py       230  TIMIT block grouping
  pipeline.py            183  Main orchestrator
  constants.py           133  Named constants
  polar.py               127  Legacy polar primitives
  projection.py          111  Maeda projection primitives
  TOTAL                 4,812

--------------------------------------------------------------------------------
Pipeline stages
--------------------------------------------------------------------------------

1. Parsing (parsing.py) -- Tokenise input, detect syllable boundaries.
2. Phonological Analysis (phonology.py) -- PanPhon features -> polar target.
   Three tiers: exact lookup, feature-based vowel, feature-based consonant.
3. Gestural Planning (gesture.py) -- V/C/pause nodes, anchors, clusters.
4. Trajectory (trajectory.py) -- Continuous Pval via arc transitions.
5. Envelope (envelope.py) -- Phoneme-class tokens (V=1.0, C=0.0, N=0.6,
   L=0.7, ...). Exponential rise/decay.
6. Maeda Projection (projection.py) -- P_i = CO[i,1] + rho*CO[i,0]*cos(CO[i,2]-theta).

--------------------------------------------------------------------------------
Data model
--------------------------------------------------------------------------------

Typed dataclasses with backward-compatible dict-style access:

  from synthSYL import PolarTarget, PipelineResult
  pt = PolarTarget(rho=0.9, theta=5.236, active_params=[0,1,2,3,4,5,6])
  print(pt.rho, pt["rho"])    # both work

  | Dataclass | Fields |
  |-----------|--------|
  | PolarTarget | rho, theta, active_params, is_vowel, syntsyl_key |
  | GestureNode | kind, rho, theta, params, seg_key, in_cluster |
  | GestureAnchor | i, pt, hold, kind, is_vowel_onset, is_word_end |
  | BlockInfo | n_steps, kind, long, pre_amp, post_amp |
  | ParseResult | flat, blocks, syllable_boundaries, word_starts |
  | PipelineResult | Pval, envelope, tokens, segments, polars, nodes, anchors |
  | SegmentDescription | key, IPA, rho, theta, is_vowel, params, features |
  | SyllableBoundary | flat_idx, prev_segments, curr_segments |

--------------------------------------------------------------------------------
Phoneme coverage
--------------------------------------------------------------------------------

Vowels (9 oral + 3 nasal):
  u /u/, o /o/, O /ɔ/, a /a/, è /ɛ/, é /e/, i /i/, y /y/, E /ø/
  + 3 nasal: /ɛ̃/, /ɑ̃/, /ɔ̃/

Consonants (18):
  b,p /b/,/p/   d,t /d/,/t/   g,k /g/,/k/
  m /m/   n /n/   N /ɲ/
  f,v /f/,/v/   s,z /s/,/z/   S,Z /ʃ/,/ʒ/
  R /ʁ/   l /l/   r /r/

Glides (3): j /j/, w /w/, H /ɥ/

--------------------------------------------------------------------------------
Input notation (synthSYL simplified)
--------------------------------------------------------------------------------

  - Phonemes: a e i o u y E O è é b d g p t k m n f v s z l r S Z N R H j w
  - Syllable boundary: .
  - Short pause: space
  - Long pause: |
  - Word boundary: space

Examples:
  "ba"       -> /ba/
  "ba.di"    -> /ba.di/   (syllable boundary)
  "ba da"    -> /ba/ /da/  (short pause)
  "ba | da"  -> /ba/ | /da/  (long pause)
  "gda"      -> /gda/  (CCV cluster)
  "stra"     -> /stra/ (CCCV ternary cluster)

--------------------------------------------------------------------------------
API reference (essentials)
--------------------------------------------------------------------------------

  panphon_pipeline(text, **kwargs)
      Main entry point. Returns PipelineResult or None.
      Key kwargs:
        T=5, nu=-1, K=1000, Kvoy=1000, Pexp=2,
        cexp=1.0, cdec=3.0,
        vowel_duration_factor=1.0,
        consonant_duration_factor=1.0,
        short_pause_duration_factor=1.0,
        long_pause_duration_factor=25.0,
        use_sigmoid_pause=False,
        sigmoid_steepness=4.0

  panphon_to_polar(seg, pv) -> PolarTarget
  parse_input(text) -> ParseResult
  compute_P(rho, theta) -> 7 Maeda params
  build_gesture_nodes(flat, polars, ...) -> nodes
  build_gesture_anchors(nodes, ...) -> anchors

--------------------------------------------------------------------------------
Dependencies
--------------------------------------------------------------------------------

  | Package | Required | Purpose |
  |---------|----------|---------|
  | numpy | Yes | Array operations |
  | nltk | Optional | English input (CMU dict) |
  | scipy | Optional | Smoothed output (Butterworth) |
  | matplotlib | Optional | Polar display, plots |

--------------------------------------------------------------------------------
Version history
--------------------------------------------------------------------------------

  v16.0.0  Modular package, 9 core modules. Named constants replace magic
           numbers. Typed dataclasses replace anonymous dicts.

--------------------------------------------------------------------------------
License
--------------------------------------------------------------------------------

Both parts: MIT. See LICENSE in each directory.

  Copyright (c) 2024-2026 vlam contributors (part 1)
  Copyright (c) 2009-2024 GIPSA-Lab (original VLAM)
  Copyright (c) 2024-2026 synthSYL contributors (part 2)
  Copyright (c) 1979 Shinji Maeda (articulatory model)

================================================================================
