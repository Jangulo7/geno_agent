"""Emit the Table 1 block of metric_audit.CLAIMED by parsing the printed table.

The audit's premise is that CLAIMED mirrors what the *manuscript prints*. Deriving
it from the recomputation instead would make the check tautological, so this reads
main.tex. Run it after editing Table 1 and paste the output over the Table 1 block
of CLAIMED; metric_audit.py then re-derives each value from the per-case artefacts
and flags any that no longer agree.

Partial coverage is what let two defects through review: Cell R's full-cohort top-1
and six of the seven overlap-absent MRR values sat in rows no CLAIMED entry pointed
at. Regenerating keeps the grid complete.

Usage:
  python gen_claimed_from_table1.py path/to/main.tex
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

# Table 1 (compact form, director feedback F19) prints top-1 only: the full
# cohort and both overlap strata of the standard lists, then the full cohort and
# the overlap-absent subset of the hard lists. Secondary metrics moved to
# Supplementary Table S13, which is generated from the same CSV the audit reads.
PRIMARY = re.compile(r"([01]\.\d{3})\}?\\cnt(?:bf)?\{(\d+)\}")
COLUMNS = (
    ("standard", "full"),
    ("standard", "overlap_present"),
    ("standard", "overlap_absent"),
    ("hard", "full"),
    ("hard", "overlap_absent"),
)


def table1_rows(tex: str):
    """Yield the body rows of Table 1."""
    body = tex.split(r"\label{tab:centrepiece}", 1)[1].split(r"\end{tabularx}", 1)[0]
    for line in body.split("\n"):
        stripped = line.strip()
        if stripped.startswith("%"):
            continue
        if r"\cnt" in stripped and stripped.endswith(r"\\"):
            yield line


def claimed_for(line: str):
    cell = line.split("&")[0].strip()
    values = PRIMARY.findall(line)
    # Cell O has no hard-variant run, so its row carries three values, not five.
    for (cohort, subset), (value, _count) in zip(COLUMNS, values, strict=False):
        yield cohort, subset, cell, "top1", value


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tex", help="path to main.tex")
    args = ap.parse_args()

    tex = Path(args.tex).read_text()
    n = 0
    print("    # --- Table 1 (compact), top-1, both candidate-list variants ---")
    for line in table1_rows(tex):
        for cohort, subset, cell, metric, value in claimed_for(line):
            print(f'    ("{cohort}", "{subset}", "{cell}", "{metric}", {value}),')
            n += 1
    print(f"    # {n} entries")


if __name__ == "__main__":
    main()
