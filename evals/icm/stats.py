"""Statistics for the ICM test, standard library only: paired t-interval, sign test, Wilcoxon signed-rank,
Holm correction, hierarchical bootstrap, pass^k, and the divergence classes of evals/dev-stack/divergence.py.

Python 3.12 or later.
"""
import functools
import math
import random
import statistics


def _betacf(a, b, x):
    """Continued fraction of the regularized incomplete beta function (Numerical Recipes, betacf)."""
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e300
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-300 else 1e-300)
        c = 1.0 + aa / c if abs(c) > 1e-300 else 1e300
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    front = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return front * _betacf(a, b, x) / a
    return 1.0 - front * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    """CDF of Student's t with df degrees of freedom."""
    x = df / (df + t * t)
    tail = 0.5 * betainc(df / 2.0, 0.5, x)
    return 1.0 - tail if t > 0 else tail


@functools.lru_cache(maxsize=1024)
def t_quantile(p, df):
    """Quantile of Student's t (bisection on t_cdf)."""
    lo, hi = -1e3, 1e3
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def paired_t(diffs, alpha=0.05):
    """Mean, (1 - alpha) t-interval, and two-sided p of the mean of the paired differences."""
    n = len(diffs)
    mean = statistics.mean(diffs) if diffs else 0.0
    if n < 2:
        return {"n": n, "mean": mean, "ci": [None, None], "p": None}
    se = statistics.stdev(diffs) / math.sqrt(n)
    if se == 0:
        return {"n": n, "mean": mean, "ci": [mean, mean], "p": 1.0 if mean == 0 else 0.0}
    q = t_quantile(1 - alpha / 2, n - 1)
    t = mean / se
    return {"n": n, "mean": mean, "ci": [mean - q * se, mean + q * se], "p": 2 * (1 - t_cdf(abs(t), n - 1)), "t": t}


def sign_test(diffs):
    """Wins, ties, losses, and the two-sided exact binomial p (ties dropped)."""
    wins = sum(d > 0 for d in diffs)
    losses = sum(d < 0 for d in diffs)
    n = wins + losses
    if n == 0:
        return {"wins": 0, "ties": len(diffs), "losses": 0, "p": 1.0}
    k = min(wins, losses)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    return {"wins": wins, "ties": len(diffs) - n, "losses": losses, "p": p}


def wilcoxon(diffs):
    """Wilcoxon signed-rank test: W+ and the two-sided p (exact for n <= 20, else normal; zeros dropped)."""
    nz = [d for d in diffs if d != 0]
    n = len(nz)
    if n == 0:
        return {"n": 0, "w_plus": 0.0, "p": 1.0}
    order = sorted(range(n), key=lambda i: abs(nz[i]))
    ranks = [0.0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and abs(nz[order[j + 1]]) == abs(nz[order[i]]):
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    w_plus = sum(r for r, d in zip(ranks, nz) if d > 0)
    total = n * (n + 1) / 2
    if n <= 20:
        counts = {0.0: 1}
        for r in ranks:
            nxt = dict(counts)
            for s, c in counts.items():
                nxt[s + r] = nxt.get(s + r, 0) + c
            counts = nxt
        all_ = 2 ** n
        extreme = min(w_plus, total - w_plus)
        p = min(1.0, 2 * sum(c for s, c in counts.items() if s <= extreme + 1e-9) / all_)
    else:
        mu = total / 2
        sd = math.sqrt(n * (n + 1) * (2 * n + 1) / 24)
        z = (w_plus - mu) / sd
        p = math.erfc(abs(z) / math.sqrt(2))
    return {"n": n, "w_plus": w_plus, "p": p}


def holm(pvalues, alpha=0.05):
    """Holm step-down: {name: (adjusted p, rejected)} for {name: p}."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m = len(items)
    out, running, stop = {}, 0.0, False
    for i, (name, p) in enumerate(items):
        adj = min(1.0, max(running, (m - i) * p))
        running = adj
        rejected = not stop and adj <= alpha
        stop = stop or not rejected
        out[name] = (adj, rejected)
    return out


def bootstrap(cell, stat, draws=10000, seed=1):
    """Percentile 95 % CI of stat over a hierarchical resample: prompts, then runs in each prompt and variant.
    cell: {prompt: {variant: [values]}}."""
    rng = random.Random(seed)
    prompts = sorted(cell)
    values = []
    for _ in range(draws):
        pick = [rng.choice(prompts) for _ in prompts]
        sample = {i: {v: [rng.choice(xs) for _ in xs] for v, xs in cell[p].items()} for i, p in enumerate(pick)}
        values.append(stat(sample))
    values.sort()
    return [values[int(0.025 * draws)], values[int(0.975 * draws) - 1]]


def pass_k(scores):
    """1 when every run of a cell has the full score, else 0."""
    return int(bool(scores) and all(s >= 1.0 for s in scores))


def divergence(base, other, n_base, n_other):
    """The class of one assertion (evals/dev-stack/divergence.py): base = passes of A, other = passes of B."""
    if other < base * n_other / max(n_base, 1):
        return "worse"
    if other == 0:
        return "gap"
    if other < n_other:
        return "chance"
    if base < n_base:
        return "skill-win"
    return "no-effect"


def fisher_one_sided(a_pass, a_n, b_pass, b_n):
    """One-sided Fisher exact p that B passes less often than A (hypergeometric lower tail of B passes)."""
    total, passes = a_n + b_n, a_pass + b_pass
    denom = math.comb(total, b_n)
    return sum(math.comb(passes, k) * math.comb(total - passes, b_n - k)
               for k in range(0, b_pass + 1) if k <= passes and b_n - k <= total - passes) / denom
