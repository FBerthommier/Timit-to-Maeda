# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""
test_contract.py — Data-contract, semantic and smoke tests for v1.1.0.

Covers:
  - the ``.npz`` data contract (keys, shapes, dtypes, finiteness, and
    the v1.1.0 ``meta`` group, AUD-016);
  - the semantic identity of Maeda indices 4/5 (LipProtrusion vs.
    LipHeight, AUD-003): a rounded vowel must yield a HIGH protrusion;
  - a ``vlam.synthwordfen`` smoke test (output duration, finiteness);
  - CLI defaults (``--ffmpeg`` resolves via PATH, AUD-012);
  - repository hygiene: no reference to the pre-v1.0.0 generation (the
    old monolithic package name and its legacy upload and home paths)
    in shipped sources (AUD-009).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys

import numpy as np
import pytest

from synthSYL import panphon_pipeline, __version__
from synthSYL.constants import MAEDA_PARAM_ORDER, FS, T_S
from synthSYL.projection import compute_P
from synthSYL.phonology import SEGMENT_REGISTRY

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAMPLES_PER_STEP = int(T_S * FS)  # 200


# ═══════════════════════════════════════════════════════════════════════
# npz data contract (AUD-016)
# ═══════════════════════════════════════════════════════════════════════

class TestNpzContract:
    """Verify the .npz files written by synthSYL.batch."""

    @pytest.fixture()
    def sample_npz_path(self, tmp_path):
        """Generate one small params npz via the real batch writer."""
        from synthSYL import batch

        input_file = tmp_path / "input.txt"
        input_file.write_text("1: ba di gu\n", encoding="utf-8")
        out_dir = tmp_path / "maeda_params"
        batch.generate_params_from_file(
            str(input_file), output_dir=str(out_dir),
            T=8, pause_duration_factor=25.0, verbose=False, plot=False,
        )
        produced = list(out_dir.glob("params_0001.npz"))
        assert produced, "batch did not produce params_0001.npz"
        return str(produced[0])

    def test_keys(self, sample_npz_path):
        data = np.load(sample_npz_path)
        for key in ("Pval", "envelope", "meta"):
            assert key in data.files, f"missing npz key: {key}"

    def test_pval_contract(self, sample_npz_path):
        Pval = np.load(sample_npz_path)["Pval"]
        assert Pval.dtype == np.float64
        assert Pval.ndim == 2
        assert Pval.shape[1] == 7
        assert np.all(np.isfinite(Pval))

    def test_envelope_contract(self, sample_npz_path):
        data = np.load(sample_npz_path)
        envelope = data["envelope"]
        Pval = data["Pval"]
        assert envelope.dtype == np.float64
        assert envelope.ndim == 1
        assert len(envelope) == Pval.shape[0] * SAMPLES_PER_STEP
        assert np.all(np.isfinite(envelope))

    def test_meta_group(self, sample_npz_path):
        """AUD-016: meta carries version, T, factors, date, git commit."""
        raw = np.load(sample_npz_path)["meta"]
        meta = json.loads(str(raw))
        assert meta["package_version"] == __version__
        assert meta["npz_format"] == "1.1"
        assert meta["T"] == 8
        assert meta["pause_duration_factor"] == 25.0
        assert meta["maeda_param_order"] == list(MAEDA_PARAM_ORDER)
        assert "created_utc" in meta
        assert "git_commit" in meta


# ═══════════════════════════════════════════════════════════════════════
# Semantic tests: Maeda index 4 = LipProtrusion, index 5 = LipHeight
# (AUD-003 — the single most regression-prone convention)
# ═══════════════════════════════════════════════════════════════════════

class TestLipConvention:
    """Rounded vowels must produce HIGH LipProtrusion at index 4."""

    def test_compute_P_rounded_vs_unrounded(self):
        u = SEGMENT_REGISTRY["u"]   # rounded, rho=1.0, theta=pi/3
        a = SEGMENT_REGISTRY["a"]   # unrounded, rho=0.8, theta=pi
        Pu = compute_P(u.rho, u.theta)
        Pa = compute_P(a.rho, a.theta)
        # With idx4=LipProtrusion: /u/ ≈ +3.0, /a/ ≈ -1.2.
        # A 4/5 swap would invert this ordering.
        assert Pu[4] > Pa[4] + 2.0
        assert Pu[4] > 2.5  # protrusion strongly active for /u/
        assert Pa[4] < -0.5  # protrusion retracted for /a/

    def test_pipeline_plateau_rounded_vs_unrounded(self):
        """The full pipeline must place the /u/ plateau above /a/ at idx 4."""
        r_u = panphon_pipeline("u", T=8)
        r_a = panphon_pipeline("a", T=8)
        mid_u = r_u.Pval[r_u.Pval.shape[0] // 2, 4]
        mid_a = r_a.Pval[r_a.Pval.shape[0] // 2, 4]
        u = SEGMENT_REGISTRY["u"]
        assert mid_u == pytest.approx(compute_P(u.rho, u.theta)[4], abs=1e-12)
        assert mid_u > mid_a + 2.0


# ═══════════════════════════════════════════════════════════════════════
# vlam synthwordfen smoke test
# ═══════════════════════════════════════════════════════════════════════

class TestSynthwordfenSmoke:
    """End-to-end audio smoke test through the vlam synthesizer."""

    def test_signal_duration_and_finiteness(self):
        vlam = pytest.importorskip("vlam")  # repo-root module via conftest
        result = panphon_pipeline("ba di gu", T=5)
        assert result is not None
        Pval, envelope = result.Pval, result.envelope
        state = vlam.VlamState.initial(vocal_tract_length_mm=195)
        config = vlam.SynthConfig(play_audio=False)
        synth = vlam.synthwordfen(
            state=state,
            articulatory_params=Pval,
            word_tokens=["O", "V", "F"],
            envelope=envelope,
            config=config,
        )
        sig = synth.signal
        # One Maeda step (10 ms) = 200 samples at 20 kHz.
        assert sig.shape == (Pval.shape[0] * SAMPLES_PER_STEP,)
        assert np.all(np.isfinite(sig))
        assert float(np.max(np.abs(sig))) > 1e-6  # non-silent signal
        assert synth.formants.shape == (Pval.shape[0], 3)


# ═══════════════════════════════════════════════════════════════════════
# CLI defaults (AUD-012)
# ═══════════════════════════════════════════════════════════════════════

class TestCliDefaults:
    """The --ffmpeg option must default to PATH resolution."""

    def test_vlamvidmaker_ffmpeg_default(self):
        script = os.path.join(REPO_ROOT, "scripts", "VLAMvidmaker.py")
        if not os.path.isfile(script):
            pytest.skip("scripts/VLAMvidmaker.py not present")
        proc = subprocess.run(
            [sys.executable, script, "--help"],
            capture_output=True, text=True, timeout=120,
        )
        assert proc.returncode == 0, proc.stderr[-500:]
        assert "--ffmpeg" in proc.stdout
        assert "default: 'ffmpeg'" in proc.stdout or "default: ffmpeg" in proc.stdout


# ═══════════════════════════════════════════════════════════════════════
# Repository hygiene (AUD-009)
# ═══════════════════════════════════════════════════════════════════════

class TestRepoHygiene:
    """No trace of the pre-v1.0.0 generation in shipped sources."""

    # Assembled from fragments so that this file itself stays clean.
    _FORBIDDEN = (
        "panphon" + "_timit_" + "plugin",
        "up" + "load/",
        "/ho" + "me/z",
    )

    def test_no_old_generation_references(self):
        offenders = []
        for sub in ("synthSYL", "scripts", "tests"):
            base = os.path.join(REPO_ROOT, sub)
            for dirpath, dirnames, filenames in os.walk(base):
                dirnames[:] = [d for d in dirnames if d != "__pycache__"]
                for fn in filenames:
                    if not fn.endswith(".py"):
                        continue
                    path = os.path.join(dirpath, fn)
                    with open(path, encoding="utf-8") as f:
                        text = f.read()
                    for token in self._FORBIDDEN:
                        if token in text:
                            offenders.append(f"{path}: '{token}'")
        assert not offenders, "old-generation references found: " + "; ".join(offenders)
