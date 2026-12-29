"""Set-valued readout (protocol A2) and threshold calibration (A5, F5).

Each candidate is thresholded on its own: answer = {c : score(c) > tau}; the
empty set is allowed. tau is calibrated on training questions with exactly one
correct answer: the midpoint between the largest wrong-candidate score and the
smallest correct-candidate score; if those overlap, the value in the overlap
that maximizes exact-set accuracy on the calibration questions, smallest such.
"""


def calibrate(questions):
    """questions: list of (scores: {cand: s}, gold: set) with len(gold) == 1."""
    qs = [(s, g) for s, g in questions if len(g) == 1]
    if not qs:
        raise ValueError("no single-answer calibration questions")
    wrong = max((v for s, g in qs for c, v in s.items() if c not in g), default=float("-inf"))
    right = min(v for s, g in qs for c, v in s.items() if c in g)
    if wrong < right:
        return (wrong + right) / 2.0, {"rule": "midpoint", "max_wrong": wrong, "min_correct": right, "n": len(qs)}
    # overlap: candidate thresholds are the score values in [right, wrong] and
    # the point just below `right`; answer = score > tau
    pts = sorted({v for s, g in qs for v in s.values() if right <= v <= wrong})
    cands = [right - 1e-12] + pts
    best, best_acc = None, -1
    for t in cands:
        acc = sum(1 for s, g in qs if {c for c, v in s.items() if v > t} == g)
        if acc > best_acc:
            best, best_acc = t, acc
    return best, {"rule": "overlap", "max_wrong": wrong, "min_correct": right, "n": len(qs), "acc": best_acc}


def readout(scores, tau):
    return {c for c, v in scores.items() if v > tau}
