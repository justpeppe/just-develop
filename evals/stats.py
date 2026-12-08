"""Exact statistics for A/B pass counts (stdlib only)."""

from __future__ import annotations

from math import comb

FAMILY_ALPHA = 0.05


def fisher_one_sided(a_pass: int, a_n: int, b_pass: int, b_n: int) -> float:
    """P(arm B has >= b_pass passes | fixed margins): one-sided Fisher exact test for B > A."""
    if min(a_n, b_n) <= 0:
        return 1.0
    total = a_pass + b_pass
    denom = comb(a_n + b_n, total)
    upper = min(b_n, total)
    return sum(comb(b_n, k) * comb(a_n, total - k) for k in range(b_pass, upper + 1)) / denom


def holm(p_values: dict[str, float], alpha: float = FAMILY_ALPHA) -> dict[str, bool]:
    """Holm step-down: return which hypotheses are rejected at family-wise `alpha`."""
    ordered = sorted(p_values.items(), key=lambda kv: kv[1])
    m = len(ordered)
    rejected: dict[str, bool] = {key: False for key in p_values}
    for rank, (key, p) in enumerate(ordered):
        if p > alpha / (m - rank):
            break
        rejected[key] = True
    return rejected
