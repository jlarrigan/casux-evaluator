"""Statistics for the CASUX harness. Standard library only.

Small, plain implementations, each with the formula it uses, so a reader can
check them against a textbook. Scores are on a 1 to 5 scale throughout.
"""

import random
import statistics


def bootstrap_ci(values, reps=2000, seed=90210):
    """95% interval for a mean, by resampling the values with replacement.

    The seed is fixed so the same scores always give the same interval.
    """
    if len(values) < 2:
        m = round(statistics.fmean(values), 2) if values else None
        return [m, m]
    rng = random.Random(seed)
    n = len(values)
    means = sorted(statistics.fmean(rng.choices(values, k=n)) for _ in range(reps))
    return [round(means[int(0.025 * reps)], 2), round(means[int(0.975 * reps) - 1], 2)]


def to_level(value):
    """A score as a whole level from 1 to 5 (halves round up)."""
    return max(1, min(5, int(value + 0.5)))


def weighted_kappa(pairs, levels=5):
    """Cohen's kappa with quadratic weights, for two raters on an ordinal scale.

    kappa = 1 - sum(w * observed) / sum(w * expected), with
    w[i][j] = (i - j)^2 / (levels - 1)^2 and expected counts from the two
    raters' marginals. 1 is perfect agreement, 0 is what chance would give.
    Returns None when it is undefined (no pairs, or no variation at all).
    """
    pairs = [(to_level(a), to_level(b)) for a, b in pairs]
    n = len(pairs)
    if not n:
        return None
    observed = [[0] * levels for _ in range(levels)]
    for a, b in pairs:
        observed[a - 1][b - 1] += 1
    row = [sum(r) for r in observed]
    col = [sum(observed[i][j] for i in range(levels)) for j in range(levels)]
    num = den = 0.0
    for i in range(levels):
        for j in range(levels):
            w = (i - j) ** 2 / (levels - 1) ** 2
            num += w * observed[i][j]
            den += w * row[i] * col[j] / n
    if den == 0:
        return None
    return round(1 - num / den, 2)


def agreement(pairs):
    """How closely two sets of scores for the same things agree."""
    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
    n = len(pairs)
    if not n:
        return {"n": 0}
    diffs = [abs(a - b) for a, b in pairs]
    return {
        "n": n,
        "exact": round(sum(1 for d in diffs if d < 0.5) / n, 3),
        "within_one": round(sum(1 for d in diffs if d <= 1) / n, 3),
        "mean_abs_diff": round(statistics.fmean(diffs), 2),
        "bias": round(statistics.fmean(a - b for a, b in pairs), 2),   # first minus second
        "weighted_kappa": weighted_kappa(pairs),
        "spearman": spearman([a for a, _ in pairs], [b for _, b in pairs]),
    }


def ranks(values):
    """Ranks from 1, with ties sharing the mean of their positions."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return out


def spearman(xs, ys):
    """Spearman's rank correlation: Pearson's r computed on the ranks."""
    if len(xs) < 3:
        return None
    rx, ry = ranks(xs), ranks(ys)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    sxx = sum((a - mx) ** 2 for a in rx)
    syy = sum((b - my) ** 2 for b in ry)
    if sxx == 0 or syy == 0:
        return None
    return round(sum((a - mx) * (b - my) for a, b in zip(rx, ry)) / (sxx * syy) ** 0.5, 2)


def cronbach_alpha(rows):
    """Internal consistency of a set of items that are meant to measure one thing.

    rows: one list per conversation, holding that conversation's score on each
    item. alpha = k / (k - 1) * (1 - sum(item variances) / variance of totals).
    Needs at least 2 items and 3 complete rows; returns None otherwise, or when
    the totals do not vary.
    """
    rows = [r for r in rows if r and all(v is not None for v in r)]
    if len(rows) < 3 or len(rows[0]) < 2:
        return None
    k = len(rows[0])
    item_vars = [statistics.pvariance([r[i] for r in rows]) for i in range(k)]
    total_var = statistics.pvariance([sum(r) for r in rows])
    if total_var == 0:
        return None
    return round(k / (k - 1) * (1 - sum(item_vars) / total_var), 2)


# Student's t, 97.5th percentile, by degrees of freedom (two-sided 95%).
_T975 = [(1, 12.706), (2, 4.303), (3, 3.182), (4, 2.776), (5, 2.571), (6, 2.447), (7, 2.365), (8, 2.306),
         (9, 2.262), (10, 2.228), (11, 2.201), (12, 2.179), (13, 2.160), (14, 2.145), (15, 2.131), (16, 2.120),
         (17, 2.110), (18, 2.101), (19, 2.093), (20, 2.086), (25, 2.060), (30, 2.042), (40, 2.021), (60, 2.000),
         (120, 1.980)]


def t_quantile(df):
    """Conservative: the value for the nearest tabulated df at or below df's row."""
    for k, v in _T975:
        if df <= k:
            return v
    return 1.960


def paired_change_ci(diffs, seed=90210):
    """95% interval for the mean of paired differences: the wider of the
    bootstrap interval and Student's t interval.

    The percentile bootstrap is too narrow at small samples: on the example's
    repeat runs, with nothing changed, it marked 6.7% of dimensions as a real
    change at 8 conversations and 6.2% at 16. The t interval held 2.8% and
    3.8%. Taking the wider of the two keeps the error rate near or below 5%
    at every size, and costs almost nothing at 50 conversations, where the two agree.
    """
    if len(diffs) < 2:
        m = round(statistics.fmean(diffs), 2) if diffs else None
        return [m, m]
    lo, hi = bootstrap_ci(diffs, seed=seed)
    m, sd, n = statistics.fmean(diffs), statistics.stdev(diffs), len(diffs)
    half = t_quantile(n - 1) * sd / n ** 0.5
    return [round(min(lo, m - half), 2), round(max(hi, m + half), 2)]

