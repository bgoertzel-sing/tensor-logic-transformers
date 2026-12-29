"""Known-answer tests, offline: CENSUS_OFFLINE=1 python3 -m unittest test_census (run in this folder)."""
import unittest
import census_count as C, dev_data as DD, gates as G, reproduce_paper, search


class T(unittest.TestCase):
    def test_paper(self):
        self.assertEqual(reproduce_paper.main(), 0)

    def test_filters(self):
        self.assertTrue(search.selftest())

    def test_known_external_trials(self):
        S = C.tied_dev()["D"]
        self.assertTrue(C.split(S, ("rizatriptan", "dexamethasone")))        # Bigal: the gates disagree
        self.assertFalse(C.split(S, ("frovatriptan", "dexketoprofen")))      # Tullo: they agree

    def test_unidentified_drug_is_unknown(self):
        self.assertIsNone(G.Gate((("nid", "adjunct", "acetaminophen"),))(("rizatriptan", "unknown")))

    def test_shared_control_and_pair_clustering(self):
        row = lambda t, p: {"trial": t, "pair": p, "class_change": True, "adjunct_classes": ["X"]}
        s = C.summary([row("t1", "a"), row("t1", "b"), row("t2", "a"), row("t3", "a")])
        self.assertEqual((s["contrasts"], s["pairs"], s["effective_n_by_rho"]["1"]), (3, 1, 1.0))

    def test_development_pair_not_new(self):                                   # review 1 F2
        ids = {c["trial"] for c in C.load() if c["dev_pair"]}
        self.assertEqual(ids, {"NCT01090050", "NCT01300546"})
        t = {"kind": "D", "status": "eligible"}
        for src in C.source_sets(t, ("naproxen", "sumatriptan"), [], False):
            self.assertNotIn(DD.SN, src)                                       # note 7: not the target pair's trials

    def test_every_metadata_trial_has_a_row(self):                             # review 1 F1
        import pubmeta
        self.assertEqual(pubmeta.check(), [])


if __name__ == "__main__":
    unittest.main()
