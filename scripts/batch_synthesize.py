# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""
batch_synthesize -- Batch WAV synthesis from Maeda parameter files
==================================================================

Step 2 of the pipeline: reads every ``params_XXXX.npz`` file (Maeda
parameters + envelope produced by ``python -m synthSYL.batch``) and
synthesizes one 16-bit PCM WAV per file at 20 kHz via the typed API of
the single-file :mod:`vlam` module.

Input contract (validated before synthesis, AUD-008/011)
--------------------------------------------------------
Each ``.npz`` must contain:

- ``Pval``     : float64 array of shape (N, 7) in the canonical Maeda
                 order (index 4 = LipProtrusion, index 5 = LipHeight;
                 see ``synthSYL.constants.MAEDA_PARAM_ORDER``).  All
                 values must be finite.  NO column swap is performed
                 here: the conversion to the internal vlam2009NN order
                 is done once inside ``vlam.compute_vlam_geometry``.
- ``envelope`` : float64 array of length N × 200 (200 audio samples
                 per Maeda step at 20 kHz / 10 ms).

Files that violate the contract are rejected with an explicit error
message; they are not silently repaired.

Usage
-----
.. code-block:: bash

    python scripts/batch_synthesize.py maeda_params/ --output_dir synth_wavs
"""

from __future__ import annotations

import os
import sys
import glob
import argparse
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write

# =============================================================================
# Import vlam (single-file module at the repository root).  When the
# repository is used without `pip install -e .`, add the repo root
# (parent of this scripts/ directory) to sys.path.
# =============================================================================
_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import vlam


# =============================================================================
# Input validation (AUD-008/011)
# =============================================================================

SAMPLES_PER_STEP = 200  # 20 kHz × 10 ms — one Maeda step per 200 samples


def load_params_npz(path: str) -> tuple[np.ndarray, np.ndarray]:
    """Load and validate a ``params_XXXX.npz`` file.

    Returns ``(Pval, envelope)``.

    Raises
    ------
    ValueError
        With an explicit message if a key is missing, a shape is wrong,
        or ``Pval`` contains non-finite values.
    """
    data = np.load(path)
    missing = [k for k in ("Pval", "envelope") if k not in data.files]
    if missing:
        raise ValueError(
            f"{path}: missing key(s) {missing} — expected an npz with "
            f"'Pval' (N, 7) and 'envelope' (N*{SAMPLES_PER_STEP},)."
        )
    Pval = data["Pval"]
    envelope = data["envelope"]
    if Pval.ndim != 2 or Pval.shape[1] != 7:
        raise ValueError(
            f"{path}: 'Pval' must have shape (N, 7), got {Pval.shape}."
        )
    if not np.all(np.isfinite(Pval)):
        n_bad = int(np.size(Pval) - np.count_nonzero(np.isfinite(Pval)))
        raise ValueError(
            f"{path}: 'Pval' contains {n_bad} non-finite (NaN/inf) values."
        )
    expected = Pval.shape[0] * SAMPLES_PER_STEP
    if envelope.ndim != 1 or len(envelope) != expected:
        raise ValueError(
            f"{path}: 'envelope' must be a 1-D array of length "
            f"N × {SAMPLES_PER_STEP} = {expected}, got shape {envelope.shape}."
        )
    return Pval.astype(float), envelope.astype(float)


# =============================================================================
# Main entry point
# =============================================================================

def main() -> None:
    parser = argparse.ArgumentParser(
        description='Batch synthesis from .npz files (Maeda parameters) -- '
                    'typed API version'
    )
    parser.add_argument('input_dir',
                        help='Directory containing the params_*.npz files')
    parser.add_argument('--output_dir', default='wav_output',
                        help='Output directory for the .wav files')
    parser.add_argument('--dur', type=int, default=16,
                        help='Duration factor T (Maeda) (default: 16)')
    parser.add_argument('--valrect', type=float, default=0.75,
                        help='VLAM soft-rectification factor (default: 0.75)')
    parser.add_argument('--cf0', type=float, default=1,
                        help='F0 scaling factor (default: 1)')
    parser.add_argument('--word', type=str, default='O V F',
                        help='Dummy tokens for synthfen (default: "O V F")')
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    # ---- Synthesizer configuration ----
    # SynthConfig replaces the scattered constants of the old syntSYL.
    # play_audio=False by default -> no need to neutralize play().
    config = vlam.SynthConfig(play_audio=False)

    # ---- Initial articulatory state ----
    # NEW SIGNATURE: VlamState.initial(vocal_tract_length_mm)
    # The 7 articulatory parameters are zero by default (as in the
    # original np.zeros(7)). No need to pass them here.
    # For a non-neutral initial state, you would do:
    #   state = vlam.VlamState.initial(195)
    #   state.params[:7] = my_ap_vector
    state = vlam.VlamState.initial(195)

    # List the .npz files sorted by index for deterministic ordering.
    files = sorted(glob.glob(os.path.join(args.input_dir, 'params_*.npz')))
    if not files:
        print(f"Error: no 'params_*.npz' file found in {args.input_dir}")
        sys.exit(1)

    print(f"{len(files)} files found.")

    word_tokens = args.word.split()

    for fname in files:
        basename = os.path.basename(fname)
        idx = int(basename.split('_')[1].split('.')[0])

        # Load + validate the data (AUD-008/011): keys, shapes, finiteness.
        # Pval is stored in the canonical Maeda order
        # [J, B, D, T, LP, LH, Hy] (idx 4 = LP, idx 5 = LH).
        # NO swap is applied here: the swap to the internal vlam2009NN
        # order (idx 4 = LH, idx 5 = LP) is performed automatically in
        # ``vlam.compute_vlam_geometry``.
        try:
            Pval, envelope = load_params_npz(fname)
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)

        # ---- New typed API: synthwordfen ----
        # Returns a SynthResult (dataclass) with .signal, .formants, .spectra
        result = vlam.synthwordfen(
            state=state,
            articulatory_params=Pval,
            word_tokens=word_tokens,
            f0_scale=args.cf0,
            soft_rect_s=args.valrect,
            duration_factor=args.dur,
            envelope=envelope,
            config=config,
        )
        sig = result.signal
        # fval in legacy layout (3, T) for backward compatibility.
        fval = result.formants.T

        # Save the signal as a 16-bit WAV at 20 kHz.
        wavfile = os.path.join(args.output_dir, f'synth_{idx:04d}.wav')
        max_val = np.max(np.abs(sig))
        if max_val < 1e-9:
            max_val = 1.0
        signal_int16 = np.int16(32767 * sig / (1.01 * max_val))
        write(wavfile, 20000, signal_int16)

        print(f'Sentence {idx:04d} -> {wavfile}  '
              f'(F1={fval[0, -1]:.0f} Hz, F2={fval[1, -1]:.0f} Hz, '
              f'F3={fval[2, -1]:.0f} Hz)')


if __name__ == '__main__':
    main()
