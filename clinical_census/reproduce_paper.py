"""Acceptance 2: the gate code reproduces paper 7.2 and 7.3. Writes results/reproduce.txt; exit 1 on any failure."""
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
import gates as G, dev_data as DD

SN, MO, FR = DD.SN, DD.MO, DD.FR
TULLO, BIGAL = ("frovatriptan", "dexketoprofen"), ("rizatriptan", "dexamethasone")
out, fails = [], []


def check(name, ok, detail):
    out.append(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    if not ok:
        fails.append(name)


def names(res):
    return sorted(repr(g) for g, _ in res["S"])


def d_fr_bound(rD, negation):
    """Largest r_D(FR) for which the shortest minimizers fire on SN and MO only (bisection, then a grid check of
    20 points from -30 up to the bound). Returns (bound, names of S*) or (None, None) if it fails anywhere."""
    def ok(x):
        res = G.select({SN: rD[SN], MO: rD[MO], FR: x}, negation)
        return {G.pattern(g, [SN, MO, FR]) for g, _ in res["S"]} == {(1, 1, 0)}, names(res)
    lo, hi = -30.0, 10.0
    if not ok(lo)[0] or ok(hi)[0]:
        return None, None
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if ok(mid)[0] else (lo, mid)
    grid = [ok(-30 + k * (lo + 30) / 19) for k in range(20)]
    if not all(g[0] for g in grid) or len({tuple(g[1]) for g in grid}) != 1:
        return None, None
    return lo, grid[0][1]


def main():
    r, lines = DD.residuals()
    out.extend(["Development residuals (dev_data.py):"] + ["  " + l for l in lines] + [""])
    rI, rD = r["I"], r["D"]
    m = DD.momentum()
    bIE = G.B * m["I"]["E"]

    # 7.2 meloxicam fold: interaction, positive grammar, sources SN and FR
    res = G.select({SN: rI[SN], FR: rI[FR]}, negation=False)
    want = ["adjunct = naproxen", "adjunct in M01A", "base = sumatriptan"]
    check("meloxicam fold: three tied shortest gates", names(res) == want, f"{names(res)} coverage {res['coverage']}")
    check("meloxicam fold: coverages 8, 8, 40", sorted(res["coverage"].values()) == [8, 8, 40], str(res["coverage"]))
    sel = res["selected"]
    delta = res["S"][0][1]
    fc = bIE + delta * sel[0](MO)
    neu = bIE + delta * sum(g(MO) for g, _ in res["S"]) / len(res["S"])
    check("meloxicam fold: selected gate is the NSAID gate, forecast +2.64, neutral -0.33",
          [repr(g) for g in sel] == ["adjunct in M01A"] and abs(fc - 2.64) < 0.006 and abs(neu + 0.33) < 0.006,
          f"selected {sel}, forecast {fc:+.3f}, neutral {neu:+.3f}, observed {m['I']['S']:+.3f}")

    # 7.2 acetaminophen fold: sources SN and MO, the always-on gate wins and misses by 5.00
    res = G.select({SN: rI[SN], MO: rI[MO]}, negation=False)
    on = [g for g in res["selected"] if g.const is True]
    d = res["S"][0][1]
    check("acetaminophen fold: always-on gate selected", bool(on) and len(res["selected"]) == 1,
          f"{names(res)}, delta {d:.3f}, error {abs(rI[FR] - d):.3f} (paper 5.00)")

    # 7.3 direct gain on all five development trials
    bnd_pos, w_pos = d_fr_bound(rD, negation=False)
    bnd_neg, w_neg = d_fr_bound(rD, negation=True)
    check("7.3 positive grammar: unique shortest minimizer is the NSAID gate", w_pos == ["adjunct in M01A"],
          f"{w_pos} for every r_D(FR) <= {bnd_pos:.3f} (paper states this minimizer, so r_D(FR) is in that range)")
    check("7.3 with negation: tied pair NSAID / not acetaminophen", w_neg == ["adjunct != acetaminophen", "adjunct in M01A"],
          f"{w_neg} for every r_D(FR) <= {bnd_neg:.3f}")
    res = G.select({SN: rD[SN], MO: rD[MO], FR: -1.0}, negation=True)
    cov = res["coverage"]
    check("7.3 coverages 40/64 and 56/64; breadth selects not-acetaminophen; delta 3.0835",
          cov == {"adjunct in M01A": 40, "adjunct != acetaminophen": 56}
          and [repr(g) for g in res["selected"]] == ["adjunct != acetaminophen"]
          and all(abs(dd - 3.0835) < 1e-9 for _, dd in res["S"]),
          f"{cov}, selected {res['selected']}, delta {[round(dd, 4) for _, dd in res['S']]}")
    act = {repr(g): [g(p) for p in (SN, SN, SN, MO, FR, TULLO, BIGAL)] for g, _ in res["S"]}
    check("Figure 5 activations (B1 B2 Sm Mo Fr Tullo Bigal)",
          act == {"adjunct in M01A": [1, 1, 1, 1, 0, 1, 0], "adjunct != acetaminophen": [1, 1, 1, 1, 0, 1, 1]}, str(act))

    # interaction fit on all five development trials, grammar with negation (used by the main count)
    res = G.select(rI, negation=True)
    out.append(f"\nMain-count interaction fit (all five, negation): S* = {names(res)}, coverage {res['coverage']}")
    out.append(f"Main-count direct fit (all five, negation): S* = {w_neg} for r_D(FR) <= {bnd_neg:.3f}")
    out.append(f"\n{len(fails)} failures")
    os.makedirs("results", exist_ok=True)
    open("results/reproduce.txt", "w").write("\n".join(out) + "\n")
    print("\n".join(out))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
