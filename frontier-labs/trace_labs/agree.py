"""Agreement between two coders, per field. python -m trace_labs.agree"""
import json
import math
from collections import Counter

from .fetch import ROOT

FIELDS = ["tier", "severity", "action_level", "contained", "fix", "tested", "found_by", "reached_outside",
          "rule_severity", "rule_external_impact", "rule_setting", "rule_model"]


def kappa(pairs):
    """Cohen's kappa. None when both coders used one single value: chance agreement is then 1
    and kappa is undefined, which is not the same as zero."""
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
    return None if pe == 1 else (po - pe) / (1 - pe)


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return (0.0, 1.0)
    p, d = k / n, 1 + z * z / n
    c, h = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def flat(r: dict) -> dict:
    return {**{f: r[f] for f in FIELDS if f in r}, "severity": "C1" if r["domains"] else "C2",
            **{"rule_" + k: v["stated"] for k, v in r["own_rules"].items()}}


def load(coder: str) -> dict:
    out = {}
    for f in sorted((ROOT / "data" / "runs").glob(f"coder{coder}_batch*.json")):
        out.update({r["slug"]: r for r in json.loads(f.read_text())})
    return out


def main():
    a, b = load("A"), load("B")
    both = sorted(a.keys() & b.keys())
    print(f"{len(both)} reports coded twice")
    for f in FIELDS:
        pairs = [(flat(a[s])[f], flat(b[s])[f]) for s in both]
        k = kappa(pairs)
        print(f"{f:22} agree {sum(x == y for x, y in pairs):2}/{len(pairs)}  kappa {'n/a ' if k is None else f'{k:.2f}'}  "
              f"A {dict(Counter(x for x, _ in pairs))}  B {dict(Counter(y for _, y in pairs))}")


if __name__ == "__main__":
    main()
