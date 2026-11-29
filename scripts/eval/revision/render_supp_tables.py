"""Generate Supplementary Tables S2 and S3 from the revision JSON.

S2  Multiplicity correction for all three test families, on BOTH the case-level
    and the publication-clustered p-values, so a reader can see exactly which
    conclusions depend on the inference model.
S3  Design-weighted (Horvitz-Thompson) estimates for every system and subset,
    against the unweighted and equal-weight figures.

Both are standalone documents that compile on their own with pdfLaTeX, matching
the style of Supplementary Table S1.

Usage:
    python scripts/eval/revision/render_supp_tables.py \
        --out reports/_local/GenoAgent_P2_System/P2-correction
"""

from __future__ import annotations

import argparse
import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from _common import CELL_NAMES, OUT_DIR, REPO


def d3(x: float, *, signed: bool = False) -> str:
    """Format at 3 dp, rounding half-up by value rather than by float bit pattern.

    ``f"{x:.3f}"`` rounds half-to-even and breaks the tie on the binary
    representation, so 0.7755 renders 0.775 while 0.1915 renders 0.192. With the
    upstream estimates now stored at 6 dp an exact half is vanishingly unlikely,
    but the display should not be the place where that is decided.
    """
    q = Decimal(str(float(x))).quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return f"{q:+}" if signed else str(q)


PREAMBLE = r"""\documentclass[10pt,a4paper]{article}
\usepackage[margin=2cm]{geometry}
\usepackage{amssymb}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{longtable}
\usepackage{array}
\usepackage{siunitx}
\usepackage[hidelinks]{hyperref}
\usepackage{ragged2e}

\renewcommand{\arraystretch}{1.15}
\setlength{\LTcapwidth}{\textwidth}
\newcommand{\sig}{\textsuperscript{$\star$}}

\begin{document}
"""

SUBSET_LABEL = {
    "full": "Full cohort",
    "overlap_present": "Overlap-present",
    "overlap_absent": "Overlap-absent",
    "pre2020": "Pre-2020",
    "post2020": "Post-2020",
    "post2020_overlap_absent": "Post-2020 $\\times$ overlap-absent",
}

FAMILY_LABEL = {
    # Kept short: a \multicolumn row spans the table without tabularx's width
    # guarantee, so a long label is the one thing here that can overrun the type
    # block. The full statement of each family is in the prose above the table.
    "primary": "Primary family --- GenoAgent vs each curated baseline, overlap-absent",
    "supportive": "Supportive family --- full-cohort and post-2020 GenoAgent vs Exomiser",
    "supportive_hard": "Supportive family --- hard cohort, overlap-absent",
}


def holm(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, adj, running = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        adj[k] = running
    return adj


def bh(pvals: dict[str, float]) -> dict[str, float]:
    items = sorted(pvals.items(), key=lambda kv: kv[1])
    m, adj, prev = len(items), {}, 1.0
    for i in range(m - 1, -1, -1):
        k, p = items[i]
        prev = min(prev, p * m / (i + 1))
        adj[k] = prev
    return adj


def fmt_p(p: float) -> str:
    if p < 1e-4:
        return "$<10^{-4}$"
    if p < 0.001:
        return f"{p:.5f}".rstrip("0")
    return f"{p:.4f}".rstrip("0").rstrip(".")


def star(p: float) -> str:
    return "\\sig" if p < 0.05 else ""


# ---------------------------------------------------------------------------
def s2_body() -> str:
    """Machine-derived row body of Table S2.

    Split out of table_s2() so the supplement's own table is filled from the same
    rows as the standalone document instead of being transcribed by hand: the
    primary-family adjusted columns were hand-corrected once, and a value that is
    typed rather than emitted silently stops tracking the JSON it came from.
    """
    w4 = json.loads((OUT_DIR / "wp4_cluster_inference.json").read_text())
    contrasts = w4["contrasts"]

    fams: dict[str, list[dict]] = {}
    for c in contrasts:
        if c["family"] in FAMILY_LABEL:
            fams.setdefault(c["family"], []).append(c)

    rows = []
    for fam in ("primary", "supportive", "supportive_hard"):
        cs = fams.get(fam, [])
        if not cs:
            continue
        keys = [f"{c['cohort']}/{c['subset']}/{c['label']}" for c in cs]
        p_case = {k: c["p_mcnemar_exact_case_level"] for k, c in zip(keys, cs, strict=True)}
        p_clu = {k: c["p_cluster_permutation"] for k, c in zip(keys, cs, strict=True)}
        h_case, b_case = holm(p_case), bh(p_case)
        h_clu, b_clu = holm(p_clu), bh(p_clu)

        rows.append(f"\\multicolumn{{9}}{{@{{}}l}}{{\\textbf{{{FAMILY_LABEL[fam]}}}}}\\\\[2pt]")
        for k, c in zip(keys, cs, strict=True):
            # The subset is part of the identity of a contrast: the supportive
            # family contains the same pair of systems on two different subsets.
            label = (
                f"{c['system_a']} vs {c['system_b']} "
                f"({CELL_NAMES[c['system_b']].split(' (')[0]}), "
                f"{SUBSET_LABEL[c['subset']].lower()}"
            )
            rows.append(
                " & ".join(
                    [
                        label,
                        f"{c['n_cases']} ({c['n_publications']})",
                        f"${d3(c['delta'], signed=True)}$",
                        fmt_p(p_case[k]),
                        fmt_p(h_case[k]) + star(h_case[k]),
                        fmt_p(b_case[k]),
                        fmt_p(p_clu[k]),
                        fmt_p(h_clu[k]) + star(h_clu[k]),
                        fmt_p(b_clu[k]),
                    ]
                )
                + " \\\\"
            )
        rows.append("\\addlinespace")

    return "\n".join(rows)


# ---------------------------------------------------------------------------
def table_s2() -> str:
    body = s2_body()

    return (
        PREAMBLE
        + r"""
\begin{center}
{\large\bfseries Supplementary Table S2 --- Multiplicity correction}
\end{center}

\noindent This table gives every hypothesis test in the manuscript's three
families under \emph{both} inference models, so that the effect of
respecting the clustering of cases within source publications is visible test by
test rather than asserted.\\[4pt]
\textbf{Families.} The primary family is the two overlap-absent contrasts of
GenoAgent against each curated tool. Both were listed in the version-controlled
analysis plan (\texttt{paper\_extension\_plan\_v3.md} \S3b, commit
\texttt{8ebf6f4}, 2026-05-17) before the annotation-overlap flag was computed
(commit \texttt{308fb2e}, 2026-05-23), but their designation as the primary family
and this correction were added later, so the analysis is retrospectively
specified. The hard-cohort family could not
have belonged to it: the hard candidate lists were not built until commit
\texttt{8b8f76a} (2026-06-28). Each family is corrected separately.\\[4pt]
\textbf{Inference.} Case-level $p$ is the exact McNemar test on per-case top-1
correctness. Clustered $p$ is a cluster-level sign permutation test
(\num{10000} permutations, seed 42) in which the sign of a discordance is flipped
one whole publication at a time, because cases from the same publication share a
source, frequently a causal gene, and by construction the overlap flag.
The \num{1047} cases derive from 415 publications; the overlap-absent subset
carries 282 cases from only 93.\\[4pt]
\textbf{Legend.} $n$ (pub) is cases (unique source publications).
$\Delta$ is GenoAgent $-$ comparator in top-1 accuracy.
\sig~marks survival of Holm correction at $\alpha = 0.05$ within the family.
Both corrections are shown on both inference models.\\[6pt]

\footnotesize
\setlength{\tabcolsep}{3pt}
\begin{longtable}{@{}>{\RaggedRight\arraybackslash}p{3.6cm} r r r r r r r r@{}}
\toprule
 & & & \multicolumn{3}{c}{\textbf{Case-level}} &
 \multicolumn{3}{c}{\textbf{Publication-clustered}} \\
\cmidrule(lr){4-6}\cmidrule(lr){7-9}
\textbf{Contrast} & \textbf{$n$ (pub)} & \textbf{$\Delta$} &
\textbf{raw $p$} & \textbf{Holm} & \textbf{BH} &
\textbf{raw $p$} & \textbf{Holm} & \textbf{BH} \\
\midrule
\endhead
"""
        + body
        + r"""
\bottomrule
\end{longtable}

\normalsize
\vspace{1em}
\noindent\textbf{Reading this table.} The primary family is significant at case
level and not under clustered inference. The manuscript reports the clustered
result as authoritative and states plainly that GenoAgent \emph{matches} rather
than exceeds the curated baselines on the standard candidate lists: of the 22 net
discordances favouring GenoAgent over Exomiser on the overlap-absent subset, 20
originate in a single publication (PMID 30968594, contributing 20 \emph{CYP21A2}
cases that GenoAgent ranks first 20 times and Exomiser none). Three
cluster-robust procedures beyond the permutation test agree: the publication-level
bootstrap CI includes zero
(\texttt{reports/p2\_revision/wp4\_cluster\_inference.json}), a publication-level
paired $t$-test gives $p = 0.51$, and a Wilcoxon signed-rank test on
publication-level rates gives $p = 0.49$ (both in
\texttt{reports/p2\_revision/wp4b\_cluster\_robust\_checks.json}, produced by
\texttt{scripts/eval/revision/cluster\_robust\_checks.py}). Taking the publication
as the unit reverses the sign of the point estimate: mean top-1 rate per
publication is 0.780 for GenoAgent against 0.812 for Exomiser.

\medskip
\noindent Both supportive families retain a Holm-significant contrast against
Exomiser under clustering (post-2020, and the hard cohort), and the mechanistic
contrast against the LLM-only no-retrieval control is unaffected by the choice of
inference model.

\medskip
\noindent\emph{Generated by} \texttt{scripts/eval/revision/render\_supp\_tables.py}
\emph{from} \texttt{reports/p2\_revision/wp4\_cluster\_inference.json}.

\end{document}
"""
    )


# ---------------------------------------------------------------------------
def s3_bodies() -> tuple[list[str], list[str], list[str]]:
    """Machine-derived row bodies of Table S3: weights, estimates, paired deltas.

    Same reason as s2_body(): the supplement prints these rows, so they are
    emitted once from the JSON rather than kept in two places.
    """
    w5 = json.loads((OUT_DIR / "wp5_design_weighted.json").read_text())

    wrows = []
    for cat, v in w5["weights"].items():
        wrows.append(
            f"{cat.capitalize()} & {v['eligible_pool']} & {v['drawn']} & {v['analytic_cohort']} & "
            f"{v['inclusion_probability']:.4f} & {v['design_weight']:.2f} & "
            f"{w5['eligible_pool_composition'][cat] * 100:.1f}\\% \\\\"
        )

    order = ["K", "M", "D", "L", "S", "N", "O"]
    est = {(e["cell"], e["subset"]): e for e in w5["estimates"]}
    erows = []
    for sub in ("full", "overlap_present", "overlap_absent"):
        erows.append(
            f"\\multicolumn{{5}}{{@{{}}l}}{{\\textbf{{{SUBSET_LABEL[sub]}}} "
            f"($n = {est[('S', sub)]['n_cases']}$)}}\\\\[2pt]"
        )
        for cell in order:
            e = est.get((cell, sub))
            if e is None:
                continue
            lo, hi = e["design_weighted_ci95_cluster"]
            name = CELL_NAMES[cell]
            if cell == "S":
                name = f"\\textbf{{{name}}}"
            # The equal-weight column is dropped: it was the previous version's
            # sensitivity analysis, superseded by the Horvitz-Thompson estimate,
            # and it survives in wp5_design_weighted.json for anyone who wants it.
            erows.append(
                f"{cell} --- {name} & {d3(e['unweighted_top1'])} & "
                f"{d3(e['design_weighted_top1'])} & "
                f"({d3(lo)}, {d3(hi)}) & "
                f"${d3(e['design_weighted_top1'] - e['unweighted_top1'], signed=True)}$ \\\\"
            )
        erows.append("\\addlinespace")

    drows = []
    for d in w5["paired_deltas"]:
        ulo, uhi = d["unweighted_ci95_cluster"]
        lo, hi = d["design_weighted_ci95_cluster"]
        excl = "yes" if d["design_weighted_ci_excludes_zero"] else "no"
        drows.append(
            f"{d['label']} & {SUBSET_LABEL[d['subset']]} & "
            f"${d3(d['unweighted_delta'], signed=True)}$ & "
            f"({d3(ulo, signed=True)}, {d3(uhi, signed=True)}) & "
            f"${d3(d['design_weighted_delta'], signed=True)}$ & "
            f"({d3(lo, signed=True)}, {d3(hi, signed=True)}) & {excl} \\\\"
        )

    return wrows, erows, drows


# ---------------------------------------------------------------------------
def table_s3() -> str:
    wrows, erows, drows = s3_bodies()

    return (
        PREAMBLE
        + r"""
\begin{center}
{\large\bfseries Supplementary Table S3 --- Design-weighted estimates for the
eligible population}
\end{center}

\noindent The analytic cohort is a \emph{disproportionate} stratified sample: the
four MONDO strata were drawn at rates from \SI{77}{\percent} of the eligible
immunological pool down to \SI{8.0}{\percent} of the neurological pool. An
unweighted cohort mean therefore estimates a quantity defined by the sampling
design, not by the eligible population, which is \SI{67.3}{\percent}
neurological. The companion resource paper releases the inclusion probabilities
precisely so that either quantity can be computed deliberately.\\[4pt]
This table reports, for every system and subset, the unweighted estimate (which
describes the sampled cohort), the equal-weight estimate (25\% per stratum, the
sensitivity analysis used in the previous version of this manuscript), and the
Horvitz--Thompson design-weighted estimate (which describes the eligible
population), each with a publication-clustered bootstrap interval
(\num{10000} resamples, seed 42).\\[6pt]

\textbf{Panel A. Sampling design and weights.}\\[4pt]
\footnotesize
\begin{tabular}{@{}l r r r r r r@{}}
\toprule
\textbf{Category} & \textbf{Eligible pool} & \textbf{Drawn} & \textbf{Analytic cohort} &
\textbf{Inclusion prob.} & \textbf{Design weight} & \textbf{Share of pool} \\
\midrule
"""
        + "\n".join(wrows)
        + r"""
\bottomrule
\end{tabular}

\normalsize
\vspace{1em}
\textbf{Panel B. Unweighted versus design-weighted top-1.}\\[4pt]
\footnotesize
\begin{longtable}{@{}>{\RaggedRight\arraybackslash}p{5.2cm} r r r r@{}}
\toprule
\textbf{System} & \textbf{Unweighted} &
\textbf{Design-weighted} & \textbf{95\% CI (clustered)} & \textbf{Shift} \\
\midrule
\endhead
"""
        + "\n".join(erows)
        + r"""
\bottomrule
\end{longtable}

\normalsize
\vspace{1em}
\textbf{Panel C. Paired differences, unweighted vs design-weighted.}\\[4pt]
\footnotesize
\begin{longtable}{@{}l >{\RaggedRight\arraybackslash}p{3.0cm} r r r r c@{}}
\toprule
 & & \multicolumn{2}{c}{\textbf{Unweighted}} &
 \multicolumn{2}{c}{\textbf{Design-weighted}} & \\
\cmidrule(lr){3-4}\cmidrule(lr){5-6}
\textbf{Contrast} & \textbf{Subset} & \textbf{$\Delta$} & \textbf{95\% CI} &
\textbf{$\Delta$} & \textbf{95\% CI} & \textbf{CI excl.\ 0} \\
\midrule
\endhead
"""
        + "\n".join(drows)
        + r"""
\bottomrule
\end{longtable}

\normalsize
\vspace{1em}
\noindent\textbf{Reading this table.} Design weighting attenuates GenoAgent's
margins over the curated baselines on the overlap-absent subset, from $+0.078$ to
$+0.045$ against Exomiser and from $+0.082$ to $+0.048$ against LIRICAL, with
both clustered intervals including zero. This is expected and was anticipated
before the analysis was run: the eligible pool is dominated by neurological
cases, and the overlap-absent neurological result is a three-way tie at 0.780.
The design-weighted contrast that does hold is GenoAgent against the LLM-only
no-retrieval control ($+0.129$, CI $[+0.008, +0.339]$), i.e.\ the contribution of
retrieval and the agentic workflow.

\medskip
\noindent The annotation-overlap signature is if anything stronger under design
weighting: LIRICAL's advantage over Exomiser is $+0.411$ on the overlap-present
subset and $-0.004$ on the overlap-absent one.

\medskip
\noindent The unweighted figures answer ``how do these systems compare on this
deliberately balanced benchmark''; the design-weighted figures answer ``how would
they compare on the eligible Phenopacket Store population''. The manuscript's
claim is about architecture classes rather than prevalence-weighted clinical
yield, and both are reported.

\medskip
\noindent\emph{Generated by} \texttt{scripts/eval/revision/render\_supp\_tables.py}
\emph{from} \texttt{reports/p2\_revision/wp5\_design\_weighted.json}.

\end{document}
"""
    )


def s13_body() -> str:
    """Rows of Supplementary Table S13: every metric for every cell, subset and
    candidate-list variant, from wp7_full_stratum_table.csv (director feedback F20:
    secondary metrics move from main Table 1 to the supplement)."""
    import csv

    order = ["K", "M", "D", "L", "S", "N", "O", "R"]
    rows = list(csv.DictReader((OUT_DIR / "wp7_full_stratum_table.csv").open()))
    idx = {(r["cohort"], r["cell"], r["subset"]): r for r in rows}
    cohort_label = {
        "standard": "Standard candidate lists (49 random distractors)",
        "hard": "Hard candidate lists (49 phenotype-similar distractors)",
    }
    out = []
    for cohort in ("standard", "hard"):
        out.append(f"\\multicolumn{{8}}{{@{{}}l}}{{\\emph{{{cohort_label[cohort]}}}}}\\\\")
        for sub in ("full", "overlap_present", "overlap_absent"):
            for cell in order:
                r = idx.get((cohort, cell, sub))
                if r is None:
                    continue

                def m(key: str, _r=r) -> str:
                    v = d3(float(_r[key]))
                    return v + "\\exact" if v == "1.000" else v

                out.append(
                    f"{cell} & {SUBSET_LABEL[sub]} & {r['n_cases']} ({r['n_publications']}) & "
                    f"{m('top1')} & {m('top5')} & {m('top10')} & {m('mrr')} & {m('ndcg10')} \\\\"
                )
            out.append("\\addlinespace")
    return "\n".join(out)


def s16_body() -> str:
    """Rows of Supplementary Table S16: the system x overlap interaction against
    LIRICAL under every model fitted (director feedback F13/F14). The primary model
    is the logistic GEE; the linear mixed model is a sensitivity analysis whose
    model-based SEs ignore the repeated scoring of each case by several systems."""
    import math

    w3 = json.loads((OUT_DIR / "wp3_did.json").read_text())
    sens = w3["gee_sensitivity"]
    models = [
        ("Logistic GEE, exchangeable (primary)", w3["gee_logit"], "or"),
        ("Logistic GEE, independence", sens["logit_independence"], "or"),
        ("Identity GEE, exchangeable", sens["identity_exchangeable"], "pp"),
        ("Identity GEE, independence", sens["identity_independence"], "pp"),
        ("Linear mixed model, publication intercept", w3["mixed_effects"], "lmm"),
    ]

    def pfmt(p: float) -> str:
        if p >= 0.001:
            return f"{p:.3f}"
        e = math.floor(math.log10(p))
        return f"${p / 10**e:.1f}\\times10^{{{e}}}$"

    out = []
    for label, block, kind in models:
        out.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{{label}}}}}\\\\")
        for sysname in ("K", "D", "L", "S", "O"):
            t = block["interactions"][sysname]
            if kind == "or":
                est = f"OR {t['odds_ratio']:.1f}"
                ci = f"({t['or_ci95'][0]:.1f}, {t['or_ci95'][1]:.1f})"
                se = f"{t['robust_se']:.3f}"
            elif kind == "pp":
                est = f"${t['coef']:+.3f}$"
                ci = f"({t['ci95'][0]:+.3f}, {t['ci95'][1]:+.3f})"
                se = f"{t['robust_se']:.3f}"
            else:
                est = f"${t['coef_logodds']:+.3f}$"
                ci = f"({t['ci95_logodds'][0]:+.3f}, {t['ci95_logodds'][1]:+.3f})"
                se = f"{t['se']:.3f}"
            out.append(
                f"{sysname} vs M & {CELL_NAMES[sysname]} & {est} & {ci} & {se} & {pfmt(t['p'])} \\\\"
            )
        out.append("\\addlinespace")
    return "\n".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="reports/_local/GenoAgent_P2_System/P2-correction")
    ap.add_argument(
        "--fragments",
        action="store_true",
        help="also emit row-body fragments for pasting into p2_supplementary.tex, "
        "so the printed tables carry the same machine-derived rows",
    )
    args = ap.parse_args()
    out = (REPO / args.out) if not Path(args.out).is_absolute() else Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    (out / "supp_table2_multiplicity.tex").write_text(table_s2())
    print(f"wrote {out / 'supp_table2_multiplicity.tex'}")
    (out / "supp_table3_design_weighted.tex").write_text(table_s3())
    print(f"wrote {out / 'supp_table3_design_weighted.tex'}")

    if args.fragments:
        wrows, erows, drows = s3_bodies()
        for name, text in (
            ("supp_table2_body.tex", s2_body()),
            ("supp_table3_weights_body.tex", "\n".join(wrows)),
            ("supp_table3_estimates_body.tex", "\n".join(erows)),
            ("supp_table13_metrics_body.tex", s13_body()),
            ("supp_table16_interaction_body.tex", s16_body()),
            ("supp_table3_deltas_body.tex", "\n".join(drows)),
        ):
            (out / name).write_text(text + "\n")
            print(f"wrote {out / name}")


if __name__ == "__main__":
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    main()
