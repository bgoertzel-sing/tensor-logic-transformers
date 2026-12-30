"""Known-answer tests of the checks made after the lock, offline: python3 -m unittest test_late_checks (in this folder)."""
import itertools, math, re, unittest
import late_checks as L, model as M, score

C = {c["contrast"]: c for c in L.contrasts()}


class T(unittest.TestCase):
    def test_interaction_is_listed_once(self):
        self.assertEqual(sorted(C), ["thc-cbd-D1", "thc-cbd-D2", "thc-cbd-I1"])

    def test_late_contrasts_by_hand(self):
        v = next(iter(L.late_sets().values()))
        self.assertAlmostEqual(L.value(C["thc-cbd-I1"], v), 100 * 14 / 49 - 20 - 16 + 100 * 6 / 54, 9)
        self.assertAlmostEqual(L.value(C["thc-cbd-D1"], v), 100 * 14 / 49 - 20, 9)
        self.assertAlmostEqual(L.value(C["thc-cbd-D2"], v), 100 * 14 / 49 - 16, 9)

    def test_first_reading_reproduces_the_locked_scores(self):
        S = {r["contrast"]: r for r in score.score(L.LATE_FILE, M.HERE + "/results/forecasts.tsv")}
        early, late = L.early_sets()["ITT (locked)"], next(iter(L.late_sets().values()))
        for k, c in C.items():
            f, y = L.forecasts(c, early), L.value(c, late)
            self.assertAlmostEqual(y, S[k]["late"], 9)
            for m in M.METHODS:
                self.assertAlmostEqual(abs(f[m] - y), S[k]["errors"][m], 2)

    def test_preprint_values_are_the_readers(self):
        for r in M.read(L.LATE_FILE):
            if r["trial"] == L.TRIAL:
                self.assertIn(f"{L.PREPRINT[r['arm']]:.1f}%", r["note"])

    def test_mitt_forecast_by_hand(self):
        e = L.early_sets()["mITT (after the lock)"]
        want = M.B * 100 * (20 / 58 - 17 / 61)
        f = L.forecasts(C["thc-cbd-D1"], e)
        self.assertAlmostEqual(f["mechanism"], want, 9)
        self.assertAlmostEqual(f["weakness"], want + 3.0835, 3)

    def test_possible_n(self):
        for a, r in L.rows(L.LATE_FILE).items():
            for n in L.possible_n()[a]:
                p = 100 * int(r["events"]) / n
                self.assertTrue(round(p) == int(r["percent"]) or round(p, 1) == L.PREPRINT[a] or str(n) == r["n"], (a, n))

    def test_arm_size_combinations_in_the_report(self):
        """Every n that fits a printed percentage: neutral closer in 6 of 90 (interaction, mITT) and in none otherwise."""
        rows, ns = L.rows(L.LATE_FILE), L.possible_n()
        arms = sorted(ns)
        got = {}
        for e, early in L.early_sets().items():
            for k, c in C.items():
                f, seen = L.forecasts(c, early), {}
                for combo in itertools.product(*(ns[a] for a in arms)):
                    y = L.value(c, {a: 100 * int(rows[a]["events"]) / n for a, n in zip(arms, combo)})
                    seen[round(y, 9)] = abs(f["weakness"] - y) - abs(f["neutral"] - y)
                    if k == "thc-cbd-I1":
                        got.setdefault((e[:4].strip(), "all"), []).append(seen[round(y, 9)])
                got[e[:4].strip(), k] = sum(d > 1e-9 for d in seen.values())
        for e, want in (("ITT", 0), ("mITT", 6)):
            d = got[e, "all"]
            self.assertEqual((len(d), sum(x > 1e-9 for x in d)), (90, want))
            self.assertEqual((got[e, "thc-cbd-D1"], got[e, "thc-cbd-D2"]), (0, 0))
        self.assertAlmostEqual(max(got["mITT", "all"]), 1.10, 2)

    def test_standard_error_by_hand(self):
        self.assertAlmostEqual(L.se([(50, 100, 1)]), 5.0, 9)
        self.assertAlmostEqual(L.se([(50, 100, 1), (50, 100, -1)]), math.sqrt(50), 9)
        self.assertAlmostEqual(L.se([(50, 100, 1), (50, 100, -1)], 0.5), 5.0, 9)

    def test_neutral_can_win(self):
        """Positive control: a low late value must come out as neutral closer, both in the reading and on the grid."""
        self.assertEqual((L.closer(-1), L.closer(0), L.closer(1)), ("weakness-selected", "equal", "neutral"))
        a, b, c, lo, hi = L.grid_reading(0.0, -10.0, [(3.0, 1.5), (2.0, 2.0)])
        self.assertEqual((a, b, c, lo, hi), (0.0, 0.5, 0.5, 0.0, 1.5))


if __name__ == "__main__":
    unittest.main()
