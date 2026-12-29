"""The five forecasts of the casewise report (PLAN.md section 4). Gates, classes and residuals come from clinical_census/.

A forecast is b x C_E + correction (paper Eq. 15). The correction depends only on the drug pair and the development
residuals, never on a value of a new trial, so every correction is already fixed before the 2 h values arrive.
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("CENSUS_OFFLINE", "1")
sys.path.insert(0, os.path.join(HERE, "..", "clinical_census"))
import classes as K, dev_data as DD, gates as G   # noqa: E402

B = G.B
SN, MO, FR = DD.SN, DD.MO, DD.FR
METHODS = ["weakness", "neutral", "unconditional", "class_pooling", "mechanism"]
ANTI_INFLAMMATORY = {"M01A", "H02A"}      # ours: ATC M01A non-steroidal anti-inflammatory, H02A systemic corticosteroids
READERS = ["R1", "R2"]


def residuals():
    """{'I': {pair: r}, 'D': {pair: r}}. The census left r_D(FR) open; Table 7's unconditional 1.67 is the mean of the
    three pair residuals (equal pair weight), which gives it."""
    r = DD.residuals()[0]
    x = {"I": dict(r["I"]), "D": dict(r["D"])}
    x["D"][FR] = 3 * 1.67 - x["D"][SN] - x["D"][MO]
    return x


def _mean0(v):
    return max(0.0, sum(v) / len(v)) if v else 0.0


def fit(x):
    """Fits all five forecasters on the pair residuals x; returns (corrections(pair) -> {method: pp or None}, selection)."""
    s = G.select(x, negation=True)
    amp = {repr(g): d for g, d in s["S"]}
    uncond = _mean0(list(x.values()))
    mech = _mean0([r for p, r in x.items() if K.classes(p[1]) & ANTI_INFLAMMATORY])

    def average(gates, pair):
        v = [(g(pair), amp[repr(g)]) for g in gates]
        return None if any(on is None for on, _ in v) else sum(on * d for on, d in v) / len(v)

    def corrections(pair):
        same = [r for p, r in x.items() if K.classes(p[1]) & K.classes(pair[1])]
        return {"weakness": average(s["selected"], pair), "neutral": average([g for g, _ in s["S"]], pair),
                "unconditional": uncond, "class_pooling": _mean0(same) if same else uncond,
                "mechanism": mech if K.classes(pair[1]) & ANTI_INFLAMMATORY else 0.0}
    return corrections, s


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def contrasts():
    return read(os.path.join(HERE, "contrasts.tsv"))


def arms(c):
    """[(arm, sign)] of a contrast: D = combination - base (Eq. 14 ff.), I = combination - base - adjunct + placebo."""
    v = [(c["comb_arm"], 1), (c["base_arm"], -1)]
    return v if c["type"] == "D" else v + [(c["adjunct_arm"], -1), (c["placebo_arm"], 1)]


def load_values(path):
    """{(trial, arm, reader): (percent, events, n, rounding)}; blank rows are 'not published'. Rounding is half a unit of the
    last printed digit of a percentage, 0 for counts."""
    out = {}
    for r in read(path):
        k = (r["trial"], r["arm"], r["reader"])
        assert k not in out and r["reader"] in READERS, k
        if r["events"] and r["n"]:
            e, n = int(r["events"]), int(r["n"])
            assert 0 <= e <= n and n > 0, k
            out[k] = (100.0 * e / n, e, n, 0.0)
        elif r["percent"]:
            assert 0 <= float(r["percent"]) <= 100, k
            out[k] = (float(r["percent"]), None, None, 0.5 * 10 ** -len(r["percent"].partition(".")[2]))
        else:
            assert not (r["events"] or r["n"]), f"incomplete count {k}"
            out[k] = None
    return out


def contrast_values(c, vals):
    """(status, {reader label: contrast in pp}). Status: agree / readers disagree / one reader only / not published."""
    got = {}
    for rd in READERS:
        v = [vals.get((c["trial"], a, rd)) for a, _ in arms(c)]
        if all(v):
            got[rd] = (v, sum(s * p[0] for p, (_, s) in zip(v, arms(c))))
    if not got:
        return "not published", {}
    if len(got) == 1:
        return "one reader only", {rd: x for rd, (_, x) in got.items()}
    a, b = got[READERS[0]][0], got[READERS[1]][0]
    same = all(p[1:3] == q[1:3] if p[1] is not None and q[1] is not None else abs(p[0] - q[0]) <= max(p[3], q[3]) + 1e-9
               for p, q in zip(a, b))
    if not same:
        return "readers disagree", {rd: x for rd, (_, x) in got.items()}
    return "agree", {"both": sum(s * min(p, q, key=lambda z: z[3])[0] for p, q, (_, s) in zip(a, b, arms(c)))}   # finer value
