"""Development data: pair-mean residuals r = C_S - b C_E of the five open development trials (paper 7.2, 7.3).

Provenance (deviation D4 of DESIGN.md):
- MOMENTUM (rizatriptan + meloxicam, NCT03896009): exact counts from the FDA clinical review of NDA 215431,
  Table 7 (2 h pain freedom) and Table 8 (2-24 h sustained pain freedom), ITT, missing = failure.
- Sumatriptan + naproxen (Brandes studies 1 and 2, Smith) and rizatriptan + acetaminophen (Freitag): arm data were not
  obtainable from open full text (journal articles are not open access; the FDA review of NDA 21-926 is a scan), so
  their pair-mean residuals are derived from the paper's own reported fits, as shown below. Because every gate fires
  on whole drug pairs, pair-mean residuals are all the selection uses (gates.py docstring).
"""
B = 0.72622
SN = ("sumatriptan", "naproxen")
MO = ("rizatriptan", "meloxicam")
FR = ("rizatriptan", "acetaminophen")

# MOMENTUM arms: (n, early successes, sustained successes)
MOMENTUM = {"comb": (428, 85, 69), "base": (419, 73, 47), "adj": (421, 49, 37), "plc": (209, 14, 11)}


def _p(arm, k):
    n, e, s = MOMENTUM[arm]
    return 100.0 * (e if k == "E" else s) / n


def momentum():
    I = {k: _p("comb", k) - _p("base", k) - _p("adj", k) + _p("plc", k) for k in "ES"}
    D = {k: _p("comb", k) - _p("base", k) for k in "ES"}
    return {"I": I, "D": D, "rI": I["S"] - B * I["E"], "rD": D["S"] - B * D["E"]}


def residuals():
    """Returns {"I": {pair: r}, "D": {pair: r or None}} plus the derivation lines."""
    m = momentum()
    bIE_mo = B * m["I"]["E"]
    # meloxicam fold (sources SN, FR; positive grammar): broad forecast +2.64 = b I_E(MO) + delta, delta = r_SN
    rI_sn = 2.64 - bIE_mo
    # check: the neutral average of three tied gates, two of which do not fire on MO, is b I_E + delta/3 = -0.33
    neutral = bIE_mo + rI_sn / 3
    # acetaminophen fold: the always-on gate, delta = mean(r_SN, r_MO), missed the held-out interaction by 5.00
    # (the lower root; the upper root r_FR = delta + 5 would put FR in the meloxicam fold's minimizer, against 7.2)
    rI_fr = (rI_sn + m["rI"]) / 2 - 5.00
    # direct gain (7.3): the tied gates fire on SN and MO with delta = 3.0835 = (r_SN + r_MO) / 2
    rD_sn = 2 * 3.0835 - m["rD"]
    lines = [
        f"MOMENTUM I_E = {m['I']['E']:+.4f}, I_S = {m['I']['S']:+.4f} (paper: observed +1.38), r_I = {m['rI']:+.4f}",
        f"MOMENTUM D_E = {m['D']['E']:+.4f}, D_S = {m['D']['S']:+.4f}, r_D = {m['rD']:+.4f}",
        f"r_I(SN) = 2.64 - b I_E(MO) = {rI_sn:+.4f}; neutral check b I_E + r/3 = {neutral:+.4f} (paper -0.33)",
        f"r_I(FR) = (r_I(SN) + r_I(MO))/2 - 5.00 = {rI_fr:+.4f}",
        f"r_D(SN) = 2 x 3.0835 - r_D(MO) = {rD_sn:+.4f}; r_D(FR) unknown, bounded by the paper's statement (see reproduce)",
    ]
    return {"I": {SN: rI_sn, MO: m["rI"], FR: rI_fr}, "D": {SN: rD_sn, MO: m["rD"], FR: None}}, lines
