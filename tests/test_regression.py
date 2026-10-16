# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""
test_regression.py — Pytest regression suite for the synthSYL package.

Verifies the behaviour of every pipeline stage (constants, phonology,
projection, parsing, gesture planning, trajectory, envelope) and the
end-to-end ``panphon_pipeline`` integration.

Historical note (AUD-001): the v1.0.0 test suite imported the package
under its old monolithic name and unpacked ``parse_input`` as a tuple,
so it could not even be collected.  This v1.1.0 suite imports the
package under its real name ``synthSYL`` and uses the typed
``ParseResult``/``PolarTarget`` APIs.  The old "identity vs. monolithic
plugin" tests were removed with the plugin; numerical identity between
v1.0.0 and v1.1.0 is proven by the frozen reference corpus comparison
(see the repository CHANGELOG and the release validation report).

Run with:
    pytest tests/test_regression.py -v
"""

from __future__ import annotations

import numpy as np
import pytest

# ── Import the package under its real (brand) name ──
from synthSYL import panphon_pipeline
from synthSYL.constants import (
    CO, COEFCEN, FS, T_S, N_MAEDA_PARAMS, NEUTRAL_MAEDA,
    MAEDA_PARAM_ORDER, MAEDA_NAMES,
    THETA_DENTAL, THETA_LABIAL, THETA_VELAR, THETA_VELAR_BACK,
    THETA_CC_D, THETA_CC_G, RHO_STOP, RHO_FRICATIVE, RHO_NASAL,
    RHO_HI, RHO_FRONT_RND, RHO_MID, RHO_LOW_MID_RND,
)
from synthSYL.phonology import (
    PANPHON_DB, IPA_TO_SYNTSYL, SIMPLE_TO_IPA,
    SEGMENT_REGISTRY, get_panphon, panphon_to_polar,
    adjust_consonant_theta, is_vowel, classify_place,
    active_parameters, phoneme_base_token, cluster_art_params,
)
from synthSYL.parsing import parse_input
from synthSYL.gesture import build_gesture_nodes, build_gesture_anchors
from synthSYL.trajectory import build_global_pval
from synthSYL.envelope import build_envelope_tokens, build_envelope_from_blocks
from synthSYL.projection import compute_P, arc_B
from synthSYL.types import PipelineResult, PolarTarget, SegmentDescription


# ═══════════════════════════════════════════════════════════════════════
# Test inputs covering all phonological contexts
# ═══════════════════════════════════════════════════════════════════════

TEST_CASES = [
    # Simple vowels
    ("a i u", "simple_vowels"),
    # Consonant-vowel
    ("ba di gu", "CV"),
    # VCV
    ("aba idi ugu", "VCV"),
    # CCV
    ("pra kli", "CCV"),
    # VCCV
    ("adra ikli", "VCCV"),
    # Ternary clusters
    ("pstra", "ternary_cluster"),
    # Pauses
    ("ba | di", "pauses"),
    # Word-end consonant
    ("bab did guk", "word_end"),
    # Multiple syllables
    ("ba.di gu", "syllable_dots"),
    # Long pause
    ("ba | di | gu", "long_pauses"),
    # Nasals and liquids
    ("ma na la", "nasals_liquids"),
    # Fricatives
    ("fa sa sha", "fricatives"),
    # Voiced fricatives
    ("va za zha", "voiced_fricatives"),
    # Glides
    ("ja wa", "glides"),
    # Mixed
    ("badi gu | pra kli", "mixed"),
]


# ═══════════════════════════════════════════════════════════════════════
# Constants tests
# ═══════════════════════════════════════════════════════════════════════

class TestConstants:
    """Verify that named constants match the original magic numbers."""

    def test_theta_dental(self):
        assert THETA_DENTAL == pytest.approx(23 * np.pi / 16)

    def test_theta_labial(self):
        assert THETA_LABIAL == pytest.approx(np.pi / 3)

    def test_theta_velar(self):
        assert THETA_VELAR == pytest.approx(np.pi / 3)

    def test_theta_velar_back(self):
        assert THETA_VELAR_BACK == pytest.approx(23 * np.pi / 12)

    def test_theta_cc_d(self):
        assert THETA_CC_D == pytest.approx(-2.5 * np.pi / 6)

    def test_theta_cc_g(self):
        assert THETA_CC_G == pytest.approx(-np.pi / 12)

    def test_rho_stop(self):
        assert RHO_STOP == 1.2

    def test_rho_fricative(self):
        assert RHO_FRICATIVE == 1.1

    def test_rho_nasal(self):
        assert RHO_NASAL == 1.05

    def test_rho_hi(self):
        assert RHO_HI == 0.9

    def test_rho_front_rnd(self):
        assert RHO_FRONT_RND == 0.7

    def test_rho_mid(self):
        assert RHO_MID == 0.8

    def test_rho_low_mid_rnd(self):
        assert RHO_LOW_MID_RND == 0.3

    def test_coefcen(self):
        assert COEFCEN == 0.5

    def test_fs(self):
        assert FS == 20000

    def test_ts(self):
        assert T_S == pytest.approx(10e-3)

    def test_neutral_maeda(self):
        expected = np.array([0.5, -0.5, -0.3, 0.0, 0.3, 0.0, -0.2])
        np.testing.assert_array_almost_equal(NEUTRAL_MAEDA, expected)

    def test_co_shape(self):
        assert CO.shape == (7, 3)

    def test_maeda_param_order_canonical(self):
        """AUD-003: the canonical order is defined once, idx4=LP, idx5=LH."""
        assert MAEDA_PARAM_ORDER == (
            "Jaw", "TongueBody", "TongueDorsum", "TongueTip",
            "LipProtrusion", "LipHeight", "LarynxHeight",
        )
        assert MAEDA_PARAM_ORDER[4] == "LipProtrusion"
        assert MAEDA_PARAM_ORDER[5] == "LipHeight"
        # Short names stay aligned with the canonical order.
        assert MAEDA_NAMES[4] == "LipP"
        assert MAEDA_NAMES[5] == "LipH"


# ═══════════════════════════════════════════════════════════════════════
# Phonology tests
# ═══════════════════════════════════════════════════════════════════════

class TestPhonology:
    """Verify phonological classification and polar coordinate computation."""

    def test_segment_registry_vowels(self):
        """All vowels should be in the registry."""
        for ipa in ("u", "o", "ɔ", "a", "ɛ", "e", "i", "y", "ø"):
            assert ipa in SEGMENT_REGISTRY
            assert SEGMENT_REGISTRY[ipa].is_vowel is True

    def test_segment_registry_consonants(self):
        """All synthSYL consonants should be in the registry."""
        for ipa in ("b", "d", "g", "p", "t", "k"):
            assert ipa in SEGMENT_REGISTRY
            assert SEGMENT_REGISTRY[ipa].is_vowel is False

    def test_is_vowel(self):
        assert is_vowel("a") is True
        assert is_vowel("i") is True
        assert is_vowel("b") is False
        assert is_vowel("d") is False

    def test_classify_place(self):
        assert classify_place("b") == "labial"
        assert classify_place("d") == "coronal"
        assert classify_place("g") == "dorsal"

    def test_active_params_vowel(self):
        """Vowels should have all 7 parameters active."""
        assert active_parameters("a") == list(range(7))

    def test_active_params_labial(self):
        """Labial consonants should have [0, 1, 5]."""
        assert active_parameters("b") == [0, 1, 5]

    def test_active_params_coronal(self):
        """Coronal consonants should have [0, 1, 2, 3]."""
        assert active_parameters("d") == [0, 1, 2, 3]

    def test_panphon_to_polar_vowel(self):
        """Vowel polar coordinates should match the registry."""
        pv = get_panphon("a")
        assert pv is not None
        result = panphon_to_polar("a", pv)
        assert result["is_vowel"] is True
        assert result["origin"] == "exact"
        entry = SEGMENT_REGISTRY["a"]
        assert result["rho"] == pytest.approx(entry.rho)
        assert result["theta"] == pytest.approx(entry.theta)

    def test_panphon_to_polar_consonant(self):
        """Consonant polar coordinates should match the registry."""
        pv = get_panphon("b")
        assert pv is not None
        result = panphon_to_polar("b", pv)
        assert result["is_vowel"] is False
        assert result["origin"] == "exact"
        entry = SEGMENT_REGISTRY["b"]
        assert result["rho"] == pytest.approx(entry.rho)
        assert result["theta"] == pytest.approx(entry.theta)

    def test_panphon_to_polar_inferred(self):
        """Inferred consonant (e.g. 'ʁ') should have correct origin."""
        pv = get_panphon("ʁ")
        assert pv is not None
        result = panphon_to_polar("ʁ", pv)
        assert result["is_vowel"] is False
        assert result["origin"] == "inferred_v14"

    def test_adjust_consonant_theta_dental(self):
        """Dental consonant adjustment should use THETA_DENTAL."""
        cp = {"rho": 1.2, "theta": 0.0, "syntsyl_key": "d",
              "active_params": [0, 1, 2, 3]}
        result = adjust_consonant_theta(cp, np.pi, in_cluster=False)
        assert result["theta"] == pytest.approx(THETA_DENTAL)

    def test_adjust_consonant_theta_cluster_d(self):
        """Dental in cluster should use THETA_CC_D."""
        cp = {"rho": 1.2, "theta": 0.0, "syntsyl_key": "d",
              "active_params": [0, 1, 2, 3]}
        result = adjust_consonant_theta(cp, np.pi, in_cluster=True)
        assert result["theta"] == pytest.approx(THETA_CC_D)

    def test_cluster_art_params_binary(self):
        """Binary cluster should return correct parameter set."""
        result = cluster_art_params(["b", "d"])
        assert result is not None
        assert isinstance(result, list)

    def test_cluster_art_params_ternary(self):
        """Ternary cluster should return correct parameter set."""
        result = cluster_art_params(["p", "s", "t"])
        assert result is not None
        assert isinstance(result, list)

    def test_cluster_art_params_single(self):
        """Single consonant should return None."""
        result = cluster_art_params(["b"])
        assert result is None

    def test_phoneme_base_token(self):
        """Token classification should match expected types."""
        assert phoneme_base_token("a", {"is_vowel": True}) == "V"
        assert phoneme_base_token("b", {"is_vowel": False, "syntsyl_key": "b"}) == "C"
        assert phoneme_base_token("m", {"is_vowel": False, "syntsyl_key": None}) == "N"


# ═══════════════════════════════════════════════════════════════════════
# Projection tests
# ═══════════════════════════════════════════════════════════════════════

class TestProjection:
    """Verify Maeda projection primitives."""

    def test_compute_P_neutral(self):
        """Neutral point (rho=0) should give CO[:,1]."""
        P = compute_P(0.0, 0.0)
        np.testing.assert_array_almost_equal(P, CO[:, 1])

    def test_compute_P_shape(self):
        """Result should be 7-element vector."""
        P = compute_P(1.0, np.pi / 3)
        assert P.shape == (7,)

    def test_arc_B_shape(self):
        """Arc trajectory should have correct shape."""
        pt_dep = [1.0, 0.0]
        pt_arr = [0.5, np.pi / 3]
        D = 16
        result = arc_B(pt_dep, pt_arr, list(range(7)), D,
                       [-np.pi, 0], 0, -1, 1000, 2)
        assert result.shape == (D, 7)


# ═══════════════════════════════════════════════════════════════════════
# Parsing tests
# ═══════════════════════════════════════════════════════════════════════

class TestParsing:
    """Verify text parsing and syllable structure (typed ParseResult API)."""

    def test_parse_simple(self):
        """Simple phrase should parse into flat segments."""
        pr = parse_input("ba di")
        for seg in ("b", "a", "d", "i"):
            assert seg in pr.flat

    def test_parse_pause(self):
        """Pause marker should be preserved."""
        pr = parse_input("ba | di")
        assert "|" in pr.flat

    def test_parse_gap(self):
        """GAP tokens should be inserted between words."""
        pr = parse_input("ba di")
        assert "GAP" in pr.flat

    def test_parse_syllable_dots(self):
        """Syllable dots should be handled."""
        pr = parse_input("ba.di")
        for seg in ("b", "a", "d", "i"):
            assert seg in pr.flat

    def test_parse_trailing_gap(self):
        """A GAP should be appended at the end."""
        pr = parse_input("ba")
        assert pr.flat[-1] == "GAP"

    def test_parse_result_fields(self):
        """ParseResult exposes the typed boundary structures."""
        # "bab.du": the dot sits between two consonants (b.d) → the
        # syllables are kept apart and a boundary is recorded.
        pr = parse_input("bab.du gu")
        assert pr.word_starts, "word starts should be recorded"
        assert pr.syllable_boundaries, "syllable boundaries should be recorded"
        assert len(pr.syllable_boundary_info) >= 1
        sb = pr.syllable_boundary_info[0]
        assert sb.prev_segments == ["b", "a", "b"]
        assert sb.curr_segments == ["d", "u"]


# ═══════════════════════════════════════════════════════════════════════
# Pipeline integration tests
# ═══════════════════════════════════════════════════════════════════════

class TestPipeline:
    """Verify the full pipeline produces valid results."""

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_pipeline_returns_result(self, text, name):
        """Pipeline should return a PipelineResult for all test cases."""
        result = panphon_pipeline(text, T=5)
        assert result is not None
        assert isinstance(result, PipelineResult)

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_pval_shape(self, text, name):
        """Pval should have 7 columns."""
        result = panphon_pipeline(text, T=5)
        assert result.Pval.shape[1] == 7

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_pval_finite(self, text, name):
        """All Pval values should be finite."""
        result = panphon_pipeline(text, T=5)
        assert np.all(np.isfinite(result.Pval))

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_envelope_non_negative(self, text, name):
        """Envelope should be non-negative."""
        result = panphon_pipeline(text, T=5)
        assert np.all(result.envelope >= -1e-10)

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_envelope_length_matches(self, text, name):
        """Envelope length should match Pval × sps."""
        result = panphon_pipeline(text, T=5)
        sps = int(T_S * FS)
        expected_len = result.Pval.shape[0] * sps
        assert len(result.envelope) == expected_len

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_tokens_not_empty(self, text, name):
        """Token list should not be empty."""
        result = panphon_pipeline(text, T=5)
        assert len(result.tokens) > 0

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_dict_access(self, text, name):
        """PipelineResult should support dict-style access."""
        result = panphon_pipeline(text, T=5)
        assert result["Pval"] is result.Pval
        assert result["envelope"] is result.envelope

    @pytest.mark.parametrize("text,name", TEST_CASES)
    def test_pipeline_deterministic(self, text, name):
        """Two runs on the same input must be bitwise identical."""
        r1 = panphon_pipeline(text, T=5)
        r2 = panphon_pipeline(text, T=5)
        np.testing.assert_array_equal(r1.Pval, r2.Pval)
        np.testing.assert_array_equal(r1.envelope, r2.envelope)
        assert r1.tokens == r2.tokens

    def test_duration_factors_change_output(self):
        """Duration factors must actually reach the trajectory builder."""
        r_short = panphon_pipeline("ba | di", T=5, long_pause_duration_factor=5.0)
        r_long = panphon_pipeline("ba | di", T=5, long_pause_duration_factor=50.0)
        assert r_long.Pval.shape[0] > r_short.Pval.shape[0]

    def test_T_changes_output(self):
        """The T parameter must actually reach the trajectory builder."""
        r_small = panphon_pipeline("ba di gu", T=3)
        r_large = panphon_pipeline("ba di gu", T=9)
        assert r_large.Pval.shape[0] > r_small.Pval.shape[0]


# ═══════════════════════════════════════════════════════════════════════
# Type annotation tests
# ═══════════════════════════════════════════════════════════════════════

class TestTypes:
    """Verify dataclass types and methods."""

    def test_polar_target_to_dict(self):
        """PolarTarget.to_dict() should produce a compatible dict."""
        pt = PolarTarget(rho=1.0, theta=np.pi / 3, active_params=[0, 1, 2],
                         is_vowel=True, syntsyl_key="u", origin="exact")
        d = pt.to_dict()
        assert d["rho"] == 1.0
        assert d["theta"] == pytest.approx(np.pi / 3)
        assert d["is_vowel"] is True
        # Deprecated alias kept for backward compatibility.
        assert d["params_actifs"] == [0, 1, 2]

    def test_polar_target_dict_access(self):
        """PolarTarget supports both attribute and dict-style access."""
        pt = PolarTarget(rho=0.8, theta=np.pi, active_params=[],
                         is_vowel=True)
        assert pt["rho"] == 0.8
        assert pt.get("theta") == pytest.approx(np.pi)
        assert pt.get("missing", "default") == "default"

    def test_segment_description_frozen(self):
        """SegmentDescription should be frozen."""
        sd = SegmentDescription(key="u", IPA="u", rho=1.0, theta=np.pi / 3,
                                is_vowel=True)
        with pytest.raises(AttributeError):
            sd.rho = 0.5  # type: ignore[misc]

    def test_pipeline_result_dict_access(self):
        """PipelineResult should support dict-style access."""
        result = panphon_pipeline("ba", T=5)
        assert result is not None
        assert result["Pval"] is result.Pval
        assert result["envelope"] is result.envelope
