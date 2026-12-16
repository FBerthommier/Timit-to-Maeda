# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""
constants.py — Named constants for the synthSYL articulatory synthesis model.

All magic numbers from the original monolithic plugin are replaced by
descriptively-named constants here.  Every value is taken verbatim from
the original code so that numerical identity is preserved.
"""

from __future__ import annotations

import numpy as np

# ═══════════════════════════════════════════════════════════════════════
# Maeda articulatory model
# ═══════════════════════════════════════════════════════════════════════
N_MAEDA_PARAMS: int = 7

# Canonical order of the 7 Maeda articulatory parameters (AUD-003).
# This is the SINGLE source of truth for the parameter order used by:
#   - Pval arrays (.npz key "Pval", shape (N, 7))
#   - the CO matrix below
#   - every plot legend and documentation table
# Index 4 is ALWAYS LipProtrusion (LP) and index 5 is ALWAYS LipHeight
# (LH).  No caller may swap columns; the conversion to the internal
# vlam2009NN order is performed once, inside vlam.compute_vlam_geometry.
MAEDA_PARAM_ORDER: tuple[str, ...] = (
    "Jaw",            # index 0 — jaw opening
    "TongueBody",     # index 1 — tongue-body position (front/back)
    "TongueDorsum",   # index 2 — tongue-dorsum height
    "TongueTip",      # index 3 — tongue-tip position
    "LipProtrusion",  # index 4 — lip protrusion/rounding (LP)
    "LipHeight",      # index 5 — vertical lip opening/aperture (LH)
    "LarynxHeight",   # index 6 — larynx height
)

# Short labels, aligned with MAEDA_PARAM_ORDER (index 4 = LP, index 5 = LH).
MAEDA_NAMES: list[str] = ["Jaw", "Body", "Dorsum", "Tip", "LipP", "LipH", "Hy"]

# Even shorter plot labels, aligned with MAEDA_PARAM_ORDER.
MAEDA_LABELS: tuple[str, ...] = ("J", "B", "D", "T", "LP", "LH", "Hy")

# CO matrix — Maeda projection coefficients (7 × 3)
# Each row: [c0, c1, c2] where P_i = c1 + rho * c0 * cos(c2 - theta)
CO: np.ndarray = np.array(
    [
        [-1.5, 0.0, np.pi],       # 0  Jaw
        [-2.5, 0.0, -np.pi / 3],  # 1  Body
        [3.0, 0.0, np.pi / 3],    # 2  Dorsum
        [-2.75, 0.5, np.pi],      # 3  Tip
        [3.0, 0.0, np.pi / 3],    # 4  LipP (protrusion)
        [2.5, 0.5, np.pi],        # 5  LipH (aperture)
        [-2.0, 0.0, np.pi / 3],   # 6  Hy
    ]
)

# ═══════════════════════════════════════════════════════════════════════
# Physical / sampling constants
# ═══════════════════════════════════════════════════════════════════════
COEFCEN: float = 0.5       # Vowel-decay coefficient (centre weight)
FS: int = 20_000            # Sampling frequency (Hz)
T_S: float = 10e-3          # Sample period (s)

# ═══════════════════════════════════════════════════════════════════════
# Polar-angle constants (theta)
# ═══════════════════════════════════════════════════════════════════════
# Standalone consonant thetas
THETA_DENTAL: float = 23 * np.pi / 16       # d, t  (dental/alveolar)
THETA_LABIAL: float = np.pi / 3             # b, p  (labial)
THETA_VELAR: float = np.pi / 3              # g, k  (velar)
THETA_VELAR_BACK: float = 23 * np.pi / 12   # g, k after back vowel (theta > pi)
THETA_CORONAL: float = 23 * np.pi / 16      # coronal (same as dental here)
THETA_GLAFF: float = np.pi / 6              # default/glotto-affricate

# Cluster consonant thetas
THETA_CC_D: float = -2.5 * np.pi / 6        # dental in cluster
THETA_CC_G: float = -np.pi / 12             # velar in cluster

# Vowel thetas (derived from PANPHON features)
THETA_V_BACK_HI: float = np.pi / 3
THETA_V_LOW: float = np.pi
THETA_V_BACK_MID_RND: float = np.pi / 2
THETA_V_BACK_MID: float = 2 * np.pi / 3
THETA_V_FRONT_RND: float = 5.5 * np.pi / 3
THETA_V_HI_RND: float = 5.5 * np.pi / 3
THETA_V_HI: float = 5 * np.pi / 3
THETA_V_TENSE: float = 3 * np.pi / 2
THETA_V_LAX: float = 4 * np.pi / 3

# Nasalization adjustment factor
THETA_NASAL_FACTOR: float = 0.97

# ═══════════════════════════════════════════════════════════════════════
# Polar-radius constants (rho)
# ═══════════════════════════════════════════════════════════════════════
RHO_STOP: float = 1.2          # Stop consonant
RHO_FRICATIVE: float = 1.1     # Fricative consonant
RHO_NASAL: float = 1.05        # Nasal consonant
RHO_HI: float = 0.9            # High vowel
RHO_FRONT_RND: float = 0.7     # Front rounded vowel
RHO_MID: float = 0.8           # Mid vowel
RHO_LOW_MID_RND: float = 0.3   # Low-mid front rounded vowel
RHO_CLUSTER_VELAR: float = 1.1 # Velar in cluster context

# Nasalization adjustment factor
RHO_NASAL_FACTOR: float = 0.95

# ═══════════════════════════════════════════════════════════════════════
# Articulatory cluster parameter sets
# ═══════════════════════════════════════════════════════════════════════
ART_CLUSTER: list[list[int]] = [
    [0, 1, 2, 5],   # labial-dental cluster
    [0, 1, 2],      # dental-dorsal cluster
]

# ═══════════════════════════════════════════════════════════════════════
# Envelope token amplitude minimums
# ═══════════════════════════════════════════════════════════════════════
TOKEN_AMPL_MIN: dict[str, float] = {
    "O": 0.00,
    "F": 1.00,
    "V": 1.00,
    "C": 0.00,
    "c": 0.00,
    "R": 0.35,
    "r": 0.45,
    "N": 0.60,
    "L": 0.70,
    "y": 0.50,
    # "E": reduced word-end vowel (ancre de fin de mot). The trajectory
    # reaches the anchor's articulatory target with a SOFT voiced
    # release (so a word-final consonant stays audible, not truncated),
    # but never at full amplitude: with the always-voiced VLAM source,
    # re-voicing this target at 1.0 synthesized an audible schwa after
    # word codas ("bEd" heard as "bEde").
    "E": 0.30,
}

_PLOSIVE_TOKENS: set[str] = {"C", "c"}

# ═══════════════════════════════════════════════════════════════════════
# Neutral Maeda state
# ═══════════════════════════════════════════════════════════════════════
NEUTRAL_MAEDA: np.ndarray = np.array(
    [0.5, -0.5, -0.3, 0.0, 0.3, 0.0, -0.2], dtype=float
)

# ═══════════════════════════════════════════════════════════════════════
# Default pipeline parameters
# ═══════════════════════════════════════════════════════════════════════
DEFAULT_T: int = 5
DEFAULT_NU: int = -1
DEFAULT_K: int = 1000
DEFAULT_KVOY: int = 1000
DEFAULT_PEXP: int = 2
DEFAULT_CEXP: float = 1.0
DEFAULT_CDEC: float = 3.0
DEFAULT_LONG_PAUSE_FACTOR: float = 25.0
DEFAULT_SHORT_PAUSE_FACTOR: float = 1.0
DEFAULT_VOWEL_FACTOR: float = 1.0
DEFAULT_CONSONANT_FACTOR: float = 1.0
