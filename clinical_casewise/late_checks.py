"""Checks made AFTER the lock (ours), on the one scored trial that separates the two rules, NCT04360044.
They stand beside results/SCORES.md and never replace it. Nothing is refitted: corrections come from the locked model.py.

  python3 late_checks.py [output.md]
"""
import math, re, sys
import model as M
import sensitivity as S

TRIAL = "NCT04360044"
PREPRINT = {"THC + CBD": 28.0, "THC": 19.6, "CBD": 16.0, "sham": 10.7}    # printed percentages, from the readers' notes
PREPRINT_DIGITS = 1
LATE_FILE, EARLY_FILE = M.HERE + "/late_values.tsv", M.HERE + "/early_values.tsv"


LABEL = {"thc-cbd-I1": "thc-cbd-I1 = thc-cbd-I2"}


def contrasts():
    """The trial's contrasts, with the interaction once: I1 and I2 are the same number in two orientations (asserted)."""
    C = {c["contrast"]: c for c in M.contrasts() if c["trial"] == TRIAL}
    a, b = C["thc-cbd-I1"], C.pop("thc-cbd-I2")
    assert sorted(M.arms(a)) == sorted(M.arms(b)) and corrections(a) == corrections(b)
    return list(C.values())


def label(c):
    return LABEL.get(c["contrast"], c["contrast"])


def rows(path):
    """{arm: row} of reader R1; the readers' percent, events and n are the same (asserted)."""
    r = [x for x in M.read(path) if x["trial"] == TRIAL]
    one, two = ({x["arm"]: x for x in r if x["reader"] == rd} for rd in M.READERS)
    assert all(one[a][k] == two[a][k] for a in one for k in ("percent", "events", "n"))
    return one


def value(c, pct):
    return sum(s * pct[a] for a, s in M.arms(c))


def late_sets():
    """Late percentages per arm under each reading of the printed numbers."""
    L = rows(LATE_FILE)
    count = lambda a: 100 * int(L[a]["events"]) / int(L[a]["n"])
    return {
        "as scored (counts where n is printed, else the article's %)": {a: count(a) if L[a]["n"] else float(L[a]["percent"]) for a in L},
        "article, printed %": {a: float(L[a]["percent"]) for a in L},
        "preprint, printed %": dict(PREPRINT),
        "counts where n is printed, else the preprint's %": {a: count(a) if L[a]["n"] else PREPRINT[a] for a in L}}


def possible_n():
    """{arm: [n]}: the printed n, and every n at which events/n rounds to a percentage printed in the article or preprint."""
    out = {}
    for a, r in rows(LATE_FILE).items():
        e = int(r["events"])
        ok = lambda n, p, digits: abs(100 * e / n - p) <= 0.5 * 10 ** -digits + 1e-9
        ns = {n for n in range(e, 65) if ok(n, float(r["percent"]), 0) or ok(n, PREPRINT[a], PREPRINT_DIGITS)}
        out[a] = sorted(ns | ({int(r["n"])} if r["n"] else set()))
    return out


def extremes(c):
    """Lowest and highest late contrast over possible_n(), each arm on its own."""
    L, N, lo, hi = rows(LATE_FILE), possible_n(), 0.0, 0.0
    for a, s in M.arms(c):
        v = [s * 100 * int(L[a]["events"]) / n for n in N[a]]
        lo, hi = lo + min(v), hi + max(v)
    return lo, hi


def early_sets():
    E = rows(EARLY_FILE)
    mitt = {a: tuple(map(int, re.search(r"mITT (\d+)/(\d+)", E[a]["note"]).groups())) for a in E}
    return {"ITT (locked)": {a: 100 * int(E[a]["events"]) / int(E[a]["n"]) for a in E},
            "mITT (after the lock)": {a: 100 * e / n for a, (e, n) in mitt.items()}}


def corrections(c):
    return M.fit(M.residuals()[c["type"]])[0]((c["base"], c["adjunct"]))


def forecasts(c, early):
    x = M.B * value(c, early)
    return {m: x + d for m, d in corrections(c).items()}


def grid():
    """{contrast: [(weakness correction, neutral correction)]} over the wide D4 grid of sensitivity.py."""
    H, C = S.half_widths()["wide"], contrasts()
    out = {c["contrast"]: [] for c in C}
    for kind in "DI":
        x0, hw = M.residuals()[kind], H[kind]
        for i in range(S.STEPS + 1):
            for j in range(S.STEPS + 1):
                f = M.fit({**x0, S.SN: x0[S.SN] + hw[S.SN] * (2 * i / S.STEPS - 1), S.FR: x0[S.FR] + hw[S.FR] * (2 * j / S.STEPS - 1)})[0]
                for c in C:
                    if c["type"] == kind:
                        r = f((c["base"], c["adjunct"]))
                        out[c["contrast"]].append((r["weakness"], r["neutral"]))
    return out


def grid_reading(base, late, pairs):
    """(shares weakness closer, equal, neutral closer; smallest and largest error difference weakness minus neutral)."""
    d = [abs(base + w - late) - abs(base + n - late) for w, n in pairs]
    k = len(d)
    return sum(x < -1e-9 for x in d) / k, sum(abs(x) <= 1e-9 for x in d) / k, sum(x > 1e-9 for x in d) / k, min(d), max(d)


def se(parts, rho=0.0):
    """Rough SE in points of a signed sum of proportions [(events, n, sign)]; rho is one assumed correlation between arms."""
    v = [(s, 100 * math.sqrt(e / n * (1 - e / n) / n)) for e, n, s in parts]
    return math.sqrt(sum(a * b * p * q * (1 if i == j else rho) for i, (a, p) in enumerate(v) for j, (b, q) in enumerate(v)))


def se_range(c, rho=0.0):
    L, N = rows(LATE_FILE), possible_n()
    v = [se([(int(L[a]["events"]), pick(N[a]), s) for a, s in M.arms(c)], rho) for pick in (min, max)]
    return min(v), max(v)


def closer(d):
    return "weakness-selected" if d < -1e-9 else "neutral" if d > 1e-9 else "equal"


def main(out=None):
    E, LS, N, C, GR = early_sets(), late_sets(), possible_n(), contrasts(), grid()
    o = ["# Checks made after the lock, ours (generated by late_checks.py)", "",
         "All on NCT04360044. The rows share arms, and I1 and I2 are the same number, shown once: **one case, not four**. "
         "The locked scores are in `SCORES.md`; nothing here replaces them. Points; difference = weakness-selected error minus neutral error.", "",
         "## 1. Late values as printed, and 2 h values on the mITT set", "",
         "| Contrast | 2 h set | Late values | Late contrast | Weakness-selected | Neutral | Error, weakness | Error, neutral | Difference | Closer |", "|" + "---|" * 10]
    for c in C:
        for en, e in E.items():
            f = forecasts(c, e)
            lo, hi = extremes(c)
            for ln, y in [(k, value(c, v)) for k, v in LS.items()] + [("lowest the printed numbers allow", lo), ("highest the printed numbers allow", hi)]:
                w, n = abs(f["weakness"] - y), abs(f["neutral"] - y)
                o.append(f"| {label(c)} | {en} | {ln} | {y:.2f} | {f['weakness']:.2f} | {f['neutral']:.2f} | {w:.2f} | {n:.2f} | {w - n:+.2f} | {closer(w - n)} |")
    o += ["", "Lowest and highest: each arm at any n for which events/n rounds to a printed percentage, or at its printed n: "
          + "; ".join(f"{a} {min(v)} to {max(v)}" for a, v in N.items()) + ".", "",
          "All five forecasts from the mITT 2 h counts:", "",
          "| Contrast | Early contrast | " + " | ".join(M.METHODS) + " |", "|" + "---|" * 7]
    for c in C:
        f = forecasts(c, E["mITT (after the lock)"])
        o.append(f"| {label(c)} | {value(c, E['mITT (after the lock)']):.2f} | " + " | ".join(f"{f[m]:.2f}" for m in M.METHODS) + " |")
    o += ["", "## 2. The wide D4 range", "",
          "Shares of an even grid, not probabilities. Late values as scored, except in the last column: the largest share over all late readings of section 1.", "",
          "| Contrast | 2 h set | Weakness-selected closer | Equal | Neutral closer | Difference, lowest to highest | Neutral closer, largest share over the late readings |", "|" + "---|" * 7]
    y0 = LS[next(iter(LS))]
    for c in C:
        for en, e in E.items():
            a, b, d, lo, hi = grid_reading(M.B * value(c, e), value(c, y0), GR[c["contrast"]])
            most = max(grid_reading(M.B * value(c, e), y, GR[c["contrast"]])[2] for y in [*(value(c, v) for v in LS.values()), *extremes(c)])
            o.append(f"| {label(c)} | {en} | {100 * a:.0f} in 100 | {100 * b:.0f} in 100 | {100 * d:.0f} in 100 | {lo:+.2f} to {hi:+.2f} | {100 * most:.0f} in 100 |")
    o += ["", "## 3. Rough sampling error of the observed late contrast", "",
          "Binomial standard errors. The first column treats arms as independent; the second assumes a correlation of 0.5 between arms (an illustration: the trial is a crossover and no pairing is published). "
          "Tie point: the late contrast at which both forecasts are equally far off. THC and CBD n are bounded as in section 1.", "",
          "| Contrast | Late contrast | SE, independent | SE, correlation 0.5 | Tie point (ITT) | Late minus tie point | Largest possible difference between the forecasts |", "|" + "---|" * 7]
    fmt = lambda r: f"{r[0]:.1f}" if f"{r[0]:.1f}" == f"{r[1]:.1f}" else f"{r[0]:.1f} to {r[1]:.1f}"
    for c in C:
        f, y = forecasts(c, E["ITT (locked)"]), value(c, y0)
        t = (f["weakness"] + f["neutral"]) / 2
        o.append(f"| {label(c)} | {y:.2f} | {fmt(se_range(c))} | {fmt(se_range(c, 0.5))} | {t:.2f} | {y - t:+.2f} | {f['weakness'] - f['neutral']:.2f} |")
    V = M.load_values(LATE_FILE)
    for c in M.contrasts():
        if c["trial"] == "PMID 15222892":
            p = [(*V[c["trial"], a, "R1"][1:3], s) for a, s in M.arms(c)]
            y = sum(s * 100 * e / n for e, n, s in p)
            o.append(f"| {c['contrast']} (does not separate) | {y:.2f} | {se(p):.1f} | {se(p, 0.5):.1f} | - | - | 0.00 |")
    t = "\n".join(o) + "\n"
    if out:
        open(out, "w", encoding="utf-8").write(t)
    print(t)


if __name__ == "__main__":
    main(*sys.argv[1:2])
