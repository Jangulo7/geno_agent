"""Deterministic checks for the P2 revision statistics (director feedback F13, F15).

F13: the primary system x overlap model is a logistic GEE clustered on source
publication. On synthetic data with a known interaction it must recover the sign
and reject the null, and its identity-link variant must reproduce the exact
difference-in-differences of the cell means (the model is saturated).

F15: the design weight is eligible / drawn, not eligible / analytic, so the three
post-draw neurological exclusions do not alter the sampling probability.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "eval" / "revision"))

pytest.importorskip("statsmodels")


def _synthetic_frame(seed: int = 0) -> pd.DataFrame:
    """Two systems, 120 publications x 3 cases. M drops when overlap is absent,
    S rises: a crossover interaction like the one in the paper."""
    rng = np.random.default_rng(seed)
    rows = []
    for pub in range(120):
        overlap = int(pub % 3 != 0)  # overlap is a publication-level property
        pub_effect = rng.normal(0, 0.5)
        for case in range(3):
            cid = f"c{pub}_{case}"
            for system, p_pres, p_abs in (("M", 0.95, 0.75), ("S", 0.65, 0.85)):
                base = p_pres if overlap else p_abs
                logit = np.log(base / (1 - base)) + pub_effect
                y = int(rng.random() < 1 / (1 + np.exp(-logit)))
                rows.append(
                    {
                        "case_id": cid,
                        "source_pmid": f"pmid{pub}",
                        "system": system,
                        "overlap": overlap,
                        "top1": y,
                    }
                )
    return pd.DataFrame(rows)


def test_gee_logit_recovers_crossover_interaction():
    from interaction_test import _gee_interactions

    df = _synthetic_frame()
    out = _gee_interactions(df, "logit", "exchangeable")
    s = out["interactions"]["S"]
    assert out["n_clusters"] == 120
    assert out["n_obs"] == len(df)
    assert s["coef"] > 0
    assert s["p"] < 0.05
    assert s["ci95"][0] < s["coef"] < s["ci95"][1]


def test_gee_identity_equals_difference_in_differences():
    from interaction_test import _gee_interactions

    df = _synthetic_frame(1)
    out = _gee_interactions(df, "identity", "independence")

    def mean(system, overlap):
        sel = df[(df.system == system) & (df.overlap == overlap)]
        return sel.top1.mean()

    did = (mean("S", 0) - mean("S", 1)) - (mean("M", 0) - mean("M", 1))
    assert out["interactions"]["S"]["coef"] == pytest.approx(did, abs=1e-4)


def test_design_weight_uses_drawn_not_analytic():
    from _common import DESIGN, design_weights

    w = design_weights()
    assert DESIGN["neurological"]["drawn"] == 250
    assert DESIGN["neurological"]["analytic"] == 247
    assert w["neurological"] == pytest.approx(3144 / 250)
    assert round(w["neurological"], 2) == 12.58
