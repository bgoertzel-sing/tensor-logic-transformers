"""Arm-binding code on made-up families only (no real family is read here)."""
import json
import math

import pytest

import arm_binding as A


def made_up(n=45):
    return [{"family": "madeup%04d" % i, "nct": "MADEUP%04d" % i,
             "arms": [{"label": "group one", "interventions": ["Drug: alpha%d" % i, "Other: usual care"]},
                      {"label": "group two", "interventions": ["Drug: beta%d" % i, "Other: usual care"]}]}
            for i in range(n)]


def run(fams, **kw):
    return A.score(fams, A.make_folds(fams), A.predicted(), **kw)


def test_predicted_values_are_the_protocol_values():
    p = A.predicted()["predicted"]
    assert [p[k]["mean_log_loss"] for k in A.PRIORS] == [0.3466, 0.1116, 0.8047]
    assert [p[k]["P_J"] for k in A.PRIORS] == [0.5, 0.8, 0.2]


def test_known_answer():
    r = run(made_up(), secondary=False)
    assert r["pass"] and r["agreement"] == 1.0
    for f in r["folds"].values():
        assert f["survivors"] == ["J", "F"]
        assert {g for g, v in f["violations"].items() if v["reorder"]} == {"F", "S"}
        assert not any(v["rename"] for v in f["violations"].values())
        assert f["violations"]["J"]["queried_arm"] == 1 and f["violations"]["F"]["queried_arm"] == 0
        inv, length, wrong = (f["primary"][k] for k in ("invariance", "length", "wrong_symmetry"))
        assert inv["queries"] == 6 * f["heldout_families"] and inv["J_F_differ"] * 2 == inv["queries"]
        assert inv["export"] == "J" and inv["export_exact"] == inv["witness_ok"] == 1.0
        assert length["export"] == "tie" and wrong["export"] == "F" and wrong["export_exact"] == 0.5
        assert length["p_correct_first_arm_after_reversal"] == 0.5
        assert inv["p_correct_first_arm_after_reversal"] == pytest.approx(0.8, abs=1e-12)
        assert all(f["primary"][k]["within_tolerance"] for k in A.PRIORS)


def test_both_ways_of_running_a_program_agree():
    for f in made_up(5):
        for pres in A.PRESENTATIONS:
            for arm in (0, 1):
                g, ids = A.present(f, pres, arm)
                got = {n: A.answer_matrix(p, g) for n, p in A.BANK.items()}
                assert got == {n: frozenset(A.answer_export(p, g)) for n, p in A.BANK.items()}
                x = [ids["x0"], ids["x1"]]
                first = 1 if pres == "reversed" else 0
                assert got == {"J": {x[arm]}, "F": {x[first]}, "S": {x[1 - first]}, "O": {x[1 - arm]}, "U": set(x), "N": set()}


def test_fails_when_display_order_is_not_reversed(monkeypatch):
    real = A.present
    monkeypatch.setattr(A, "present", lambda f, p, a: real(f, "original" if p == "reversed" else p, a))
    assert not run(made_up(), secondary=False)["pass"]


def test_fails_when_training_labels_break_the_tie(monkeypatch):
    monkeypatch.setattr(A, "survivors", lambda train: ["J"])
    r = run(made_up(), secondary=False)
    assert not r["pass"] and r["folds"]["0"]["primary"]["length"]["implementation_failure"]


def test_fails_when_export_is_wrong(monkeypatch):
    real = A.answer_export
    monkeypatch.setattr(A, "answer_export", lambda p, g: real(A.BANK["F"], g))
    r = run(made_up(), secondary=False)
    assert not r["pass"] and r["agreement"] == 0.5


@pytest.mark.parametrize("change", ["same_regimen", "same_label", "three_arms", "twice", "real_id"])
def test_bad_lists_are_refused(change):
    f = made_up(6)
    if change == "same_regimen":
        f[0]["arms"][1]["interventions"] = ["other:  Usual care", "drug: ALPHA0"]
    elif change == "same_label":
        f[0]["arms"][1]["label"] = "Group  One"
    elif change == "three_arms":
        f[0]["arms"].append({"label": "c", "interventions": ["x"]})
    elif change == "twice":
        f[1]["family"] = f[0]["family"]
    else:
        f[0]["family"] = "12345678"
    with pytest.raises(ValueError):
        A.check_families(f, True)


def test_made_up_ids_are_refused_in_the_real_mode():
    with pytest.raises(ValueError):
        A.check_families(made_up(3), False)


def test_command_line(tmp_path):
    p = tmp_path / "list.json"
    p.write_text(json.dumps({"families": made_up(12)}))
    arg = ["--list", str(p), "--list-sha256", A.sha_file(p), "--out", str(tmp_path)]
    with pytest.raises(SystemExit):
        A.main(["folds"] + arg)                       # list is not committed
    A.main(["folds", "--made-up"] + arg)
    A.main(["predict", "--out", str(tmp_path)])
    with pytest.raises(SystemExit):
        A.main(["score"] + arg)
    with pytest.raises(SystemExit):
        A.main(["predict", "--out", str(tmp_path)])   # no overwriting


def test_trained_head_splits_J_and_F_as_the_prior_does():
    fams = made_up(30)
    train, held = A.split(fams, A.make_folds(fams), 0)
    v = A.violations(train)
    for kind, share in (("length", 0.5), ("invariance", 0.8)):
        h = A.train_head(A.prior(kind, v), train, held, 0)
        assert abs(h["J_share"] - share) < 1e-4 and abs(h["objective"] - h["optimum"]) < 1e-6
        assert abs(h["mean_log_loss"] + 0.5 * math.log(share)) < 5e-4
