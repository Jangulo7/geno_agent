"""Rank-1 tie diagnostics for the agentic cells, from the saved per-case rankings.

Backs the Results 4.1 statements on Cell D's rank-1 resolution (mean genes tied at
the top score, share of cases where the causal gene loses the tie-break, top-1 if
those ties were resolved in its favour) and the tie burden of Cells L and O. Before
this script those figures had no committed machine-readable source (code audit,
director-feedback revision).

Output: reports/p2_revision/tie_diagnostics.json. Deterministic, no inference.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CELLS = {
    "D": "cell_D_multi_hybrid",
    "L": "cell_L_rerank_inside_d",
    "O": "cell_O_llm_only",
}
OUT = REPO / "reports" / "p2_revision" / "tie_diagnostics.json"


def score_of(g: dict) -> float | None:
    for k in ("aggregate_confidence", "score", "confidence"):
        if k in g and g[k] is not None:
            return float(g[k])
    return None


def main() -> None:
    out = {
        "question": "How many genes tie at the top score, and how often does the causal gene lose that tie?"
    }
    for cell, d in CELLS.items():
        files = sorted((REPO / "data" / "eval_1050" / d).glob("*.json"))
        n = tied_sum = lost = in_tie = top1 = 0
        for f in files:
            rows = json.loads(f.read_text())
            if not isinstance(rows, list) or not rows:
                continue
            scores = [score_of(g) for g in rows]
            if any(s is None for s in scores):
                continue
            n += 1
            best = max(scores)
            tie = [g for g, s in zip(rows, scores, strict=True) if s == best]
            tied_sum += len(tie)
            causal_in_tie = any(g.get("is_causal") for g in tie)
            causal_rank1 = any(g.get("is_causal") and g.get("final_rank") == 1 for g in rows)
            in_tie += causal_in_tie
            top1 += causal_rank1
            lost += causal_in_tie and not causal_rank1
        out[cell] = {
            "n_cases": n,
            "mean_tied_at_top_score": round(tied_sum / n, 2) if n else None,
            "share_causal_lost_tie_break": round(lost / n, 4) if n else None,
            "top1": round(top1 / n, 4) if n else None,
            "top1_if_ties_resolved_for_causal": round(in_tie / n, 4) if n else None,
            "n_causal_in_top_tie": in_tie,
        }
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
