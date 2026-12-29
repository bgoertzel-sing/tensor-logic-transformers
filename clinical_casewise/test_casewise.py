"""Known-answer tests, offline: python3 -m unittest test_casewise (in this folder). All late values here are made up."""
import os, tempfile, unittest
import forecast, model as M, score, sensitivity as S


def write(path, value):
    """value(trial, arm, reader) -> (percent, events, n) as strings"""
    with open(path, "w") as f:
        f.write("trial\tarm\treader\tpercent\tevents\tn\n")
        for t, a in dict.fromkeys((c["trial"], a) for c in M.contrasts() for a, _ in M.arms(c)):
            for r in M.READERS:
                f.write("\t".join((t, a, r, *value(t, a, r))) + "\n")
    return path


class T(unittest.TestCase):
    def test_table7(self):
        f = M.fit(M.residuals()["D"])[0](("rizatriptan", "dexamethasone"))
        e = M.B * 100 * (38 / 65 - 30 / 59)
        for want, got in ((5.53, e), (7.07, e + f["neutral"]), (8.61, e + f["weakness"]), (7.20, e + f["unconditional"])):
            self.assertEqual(f"{got:.2f}", f"{want:.2f}")

    def test_tullo_does_not_separate(self):
        f = M.fit(M.residuals()["D"])[0](("frovatriptan", "dexketoprofen"))
        self.assertAlmostEqual(f["weakness"], 3.0835, 6)
        self.assertEqual(f["weakness"], f["neutral"])

    def test_tie_breaks_where_the_census_found_it(self):
        x = M.residuals()["D"]
        v = S.breaks(x, M.FR, 0.0, 3.0)
        self.assertEqual(len(v), 1)
        self.assertAlmostEqual(v[0][0], 1.386, 3)

    def test_all_thirteen_decided(self):
        t = M.read(M.HERE + "/trials.tsv")
        self.assertEqual((len(t), len({r["trial"] for r in t})), (13, 13))
        census = {r["id"] for r in M.read(M.HERE + "/../clinical_census/design_table.tsv") if r["status"] in ("eligible", "unclear")}
        self.assertEqual({r["trial"] for r in t}, census)
        named = [x for r in t if r["decision"] == "in" for x in r["contrasts"].split("; ")]
        self.assertEqual(named, [c["contrast"] for c in M.contrasts()])

    def test_contrast_arithmetic_and_rounding(self):
        c = {"trial": "t", "type": "I", "comb_arm": "c", "base_arm": "b", "adjunct_arm": "a", "placebo_arm": "p"}
        v = {("t", k, r): (x, None, None, 0.5) for k, x in zip("cbap", (40, 30, 20, 10)) for r in M.READERS}
        self.assertEqual(M.contrast_values(c, v), ("agree", {"both": 0}))          # paper 7.1's worked example
        v["t", "c", "R2"] = (40.4, 202, 500, 0.0)                                  # 40 as printed against 202/500
        self.assertEqual(M.contrast_values(c, v)[0], "agree")
        v["t", "c", "R2"] = (41.0, None, None, 0.5)
        self.assertEqual(M.contrast_values(c, v)[0], "readers disagree")
        v["t", "c", "R2"] = None
        self.assertEqual(M.contrast_values(c, v)[0], "one reader only")

    def test_scoring_on_made_up_values(self):
        trials = list(dict.fromkeys(c["trial"] for c in M.contrasts()))
        clash, missing, early_clash = trials[1], trials[3], trials[0]
        comb = {c["comb_arm"] for c in M.contrasts()}
        with tempfile.TemporaryDirectory() as d:
            e = write(d + "/e.tsv", lambda t, a, r: ("", str(30 + 10 * (a in comb) + (t == early_clash and a in comb and r == "R2")), "100"))
            F = forecast.main(e, d)
            l = write(d + "/l.tsv", lambda t, a, r: ("", "", "") if t == missing else
                      ("", str(20 + 10 * (a in comb) + (t == clash and r == "R2" and a in comb)), "100"))
            R = score.score(l, d + "/forecasts.tsv")
            text = score.table(R)
        self.assertEqual({r["reader"] for r in F if r["trial"] == early_clash}, {"R1", "R2"})   # a forecast for both
        for r in R:
            if r["trial"] == clash:
                self.assertTrue(r["verdict"].startswith("not settled") and r["errors"] is None)
            elif r["trial"] == missing:
                self.assertTrue(r["verdict"].startswith("not scored"))
            else:
                self.assertIsNotNone(r["errors"])
                self.assertEqual(r["separates"] == "no", "does not separate" in r["verdict"])
        x = next(r for r in R if r["contrast"] == "thc-cbd-D1")                     # early +10, late +10
        self.assertAlmostEqual(x["errors"]["weakness"], abs(7.2622 + 3.0835 - 10), 3)
        self.assertAlmostEqual(x["errors"]["neutral"], abs(7.2622 + 3.0835 / 2 - 10), 3)
        self.assertIn("not settled", text)

    def test_value_tables_list_every_arm_for_both_readers(self):
        want = {(c["trial"], a, r) for c in M.contrasts() for a, _ in M.arms(c) for r in M.READERS}
        for name in ("early_values.tsv", "late_values.tsv"):
            self.assertEqual(set(M.load_values(os.path.join(M.HERE, name))), want)


if __name__ == "__main__":
    unittest.main()
