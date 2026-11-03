"""TCB v1 - statistics script

Usage:
    python scripts/stats.py            # print every table
    python scripts/stats.py --json     # machine-readable output

Data: data/token-bench-10k.csv
    columns = kind, chars, tokens, chars_per_token, est_tokens, err_pct
    est_tokens = ceil(chars/4); err_pct = (est - tokens) / tokens * 100

Stdlib only - no install step.
"""
import csv
import json
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path

_HERE = Path(__file__).resolve().parent
DATA = next(
    (p for p in (_HERE.parent / "data" / "token-bench-10k.csv", _HERE / "data" / "token-bench-10k.csv") if p.exists()),
    _HERE.parent / "data" / "token-bench-10k.csv",
)


def pct(values, p):
    """线性插值分位数（与 numpy 默认一致）"""
    v = sorted(values)
    k = (len(v) - 1) * p / 100
    f = int(k)
    c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


def describe(rows):
    cpt = [float(r["chars_per_token"]) for r in rows]
    err = [float(r["err_pct"]) for r in rows]
    absv = [abs(e) for e in err]
    n = len(err)
    return {
        "n": n,
        "median_cpt": round(st.median(cpt), 3),
        "p5_cpt": round(pct(cpt, 5), 3),
        "p95_cpt": round(pct(cpt, 95), 3),
        "median_abs_err_pct": round(st.median(absv), 2),
        "p5_err_pct": round(pct(err, 5), 1),
        "p95_err_pct": round(pct(err, 95), 1),
        "pct_off_gt20": round(sum(1 for e in err if abs(e) > 20) / n * 100, 1),
        "pct_over_gt20": round(sum(1 for e in err if e > 20) / n * 100, 1),
        "pct_under_gt20": round(sum(1 for e in err if e < -20) / n * 100, 1),
    }


def main():
    rows = list(csv.DictReader(DATA.open(encoding="utf-8")))
    groups = defaultdict(list)
    for r in rows:
        groups[r["kind"]].append(r)

    out = {"note": "cjk group has n=1 - not a statistical result, do not cite as one", "ALL": describe(rows)}
    for k in ("prose", "code", "structured", "cjk"):
        if k in groups:
            out[k] = describe(groups[k])
    out["kind_dist"] = dict(Counter(r["kind"] for r in rows))

    tot_c = sum(int(r["chars"]) for r in rows)
    tot_t = sum(int(r["tokens"]) for r in rows)
    out["batch"] = {
        "chars": tot_c,
        "tokens": tot_t,
        "weighted_cpt": round(tot_c / tot_t, 3),
        "chars4_err_pct": round((tot_c / 4 - tot_t) / tot_t * 100, 2),
    }

    if "--json" in sys.argv:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return

    print(f"dataset: {DATA.name}  rows={len(rows)}")
    print(f"groups:  {out['kind_dist']}\n")
    hdr = (f"{'group':<11}{'n':>6}{'med cpt':>9}{'p5':>8}{'p95':>8}"
           f"{'med abs err':>13}{'>20%':>8}{'over':>8}{'under':>8}")
    print(hdr)
    print("-" * len(hdr))
    for k in ("ALL", "prose", "code", "structured", "cjk"):
        if k not in out:
            continue
        d = out[k]
        print(f"{k:<11}{d['n']:>6}{d['median_cpt']:>9.3f}{d['p5_cpt']:>8.3f}{d['p95_cpt']:>8.3f}"
              f"{d['median_abs_err_pct']:>12.2f}%{d['pct_off_gt20']:>7.1f}%"
              f"{d['pct_over_gt20']:>7.1f}%{d['pct_under_gt20']:>7.1f}%")
    b = out["batch"]
    print(f"\nbatch: {b['chars']:,} chars / {b['tokens']:,} tokens")
    print(f"weighted chars-per-token = {b['weighted_cpt']}")
    print(f"chars/4 batch error = {b['chars4_err_pct']:+.2f}%  (the mean hides the rows)")
    if out.get("cjk", {}).get("n", 0) <= 5:
        print(f"\n!! cjk group has n={out['cjk']['n']} - any 'Chinese' claim cannot cite this group")


if __name__ == "__main__":
    main()
