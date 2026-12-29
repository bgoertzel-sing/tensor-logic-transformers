"""How many held-out families with a real disagreement does a family-clustered 95% bootstrap interval need?

Every such family is given an effect of +1 or -1 and every other family 0. Resampling many families with replacement
draws each one about Poisson(1) times (approximation), so the resampled sum is Poisson(a) - Poisson(b) for a families
in favour and b against. The interval excludes 0 on the positive side when P(sum <= 0) < 0.025. No simulation.
All effect shares here are assumed, not measured.
"""
import json, math, os


def pois(lam, n):
    p = [math.exp(-lam)]
    for k in range(1, n):
        p.append(p[-1] * lam / k)
    return p


def excludes_zero(a, b):
    if a <= b:
        return False
    n = int(a + 12 * math.sqrt(a + 1) + 20)
    pa, pb = pois(a, n), pois(b, n)
    tail, le = 0.0, 0.0
    cum = [0.0] * n
    for k in range(n):
        tail += pa[k]
        cum[k] = tail
    for k in range(n):
        le += pb[k] * cum[k]
    return le < 0.025


def power(d, p):
    return sum(math.comb(d, a) * p**a * (1 - p)**(d - a) for a in range(d + 1) if excludes_zero(a, d - a))


if __name__ == "__main__":
    assert not excludes_zero(3, 0) and excludes_zero(4, 0)  # exp(-3) = 0.050, exp(-4) = 0.018
    out = {}
    for p in (1.0, 0.9, 0.8, 0.7, 0.6):
        d = 1
        while not all(power(x, p) >= 0.8 for x in range(d, d + 5)):
            d += 1
        out[str(p)] = d
        print(f"share of disagreeing families favouring one side {p}: {d} families for 80% power")
    here = os.path.dirname(os.path.abspath(__file__)) + "/results"
    os.makedirs(here, exist_ok=True)
    json.dump({"families_needed_for_80pct_power": out, "minimum_if_all_agree": 4}, open(here + "/power.json", "w"), indent=1)
