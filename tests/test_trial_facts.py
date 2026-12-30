"""P2b scoring script on made-up sheets. No article, trial or reader value is used."""
import csv, os, subprocess, sys
import pytest

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "trial_facts")
sys.path.insert(0, HERE)
import trial_score as s  # noqa: E402

ARMS = ["pmcid", "string_id", "string", "arm", "arm_at", "receives", "receives_at", "note"]
PROMPTS = ["pmcid", "prompt", "outcome", "int", "cmp", "contrast", "contrast_at", "endpoint", "endpoint_at", "time",
           "time_at", "polarity", "evidence", "note"]


def made_up(n=40):
    """n articles, three strings each (S3 names the arm of S1 in half of them), two prompts each."""
    arms, prompts = [], []
    for i in range(n):
        p = str(9000 + i)
        for j, a in enumerate(["A1", "A2", "A1" if i % 2 else "A3"]):
            arms.append(dict(pmcid=p, string_id=f"S{j + 1}", string=f"made-up {j}", arm=a, arm_at="0-5",
                             receives=f"drug {'xyz'[(i + j) % 3]}", receives_at="0-5", note=""))
        for q in range(2):
            c = ["true", "true", "unknown", "false"][(i + q) % 4]
            pol = ["increased", "decreased", "no difference"][(i + q) % 3] if c == "true" else "unknown"
            v = "unknown" if c == "false" else "true" if i % 2 else "unknown"
            t = "unknown" if c == "false" else f"{i % 4 + 1} wk after start"
            prompts.append(dict(pmcid=p, prompt=f"{i}_{q}", outcome="made-up", int="S1", cmp="S2", contrast=c,
                                contrast_at="1-9", endpoint=v, endpoint_at="1-9", time=t, time_at="1-9", polarity=pol,
                                evidence="" if pol == "unknown" else "100-150", note=""))
    return arms, prompts


def write(d, arms, prompts):
    d.mkdir()
    for name, cols, rows in (("arms", ARMS, arms), ("prompts", PROMPTS, prompts)):
        with open(d / f"{name}_1.tsv", "w", newline="") as f:
            w = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar=None)
            w.writeheader()
            w.writerows(rows)
    return s.read(str(d))


def test_kappa_by_hand():
    # table 20/5/10/15: Po 0.7, Pe 0.5, kappa 0.4
    a = ["y"] * 25 + ["n"] * 25
    b = ["y"] * 20 + ["n"] * 5 + ["y"] * 10 + ["n"] * 15
    n, po, pe, k = s.kappa(a, b)
    assert (n, po, pe) == (50, 0.7, 0.5) and k == pytest.approx(0.4)
    assert s.kappa(["t"] * 5, ["t"] * 5)[3] is None


def test_identical_passes(tmp_path):
    A, B = write(tmp_path / "a", *made_up()), write(tmp_path / "b", *made_up())
    rep, gold = s.score(A, B)
    assert all(r["usable"] and r["kappa"] == pytest.approx(1) for r in rep.values())
    assert gold["polarity"]["9000", "0_0"] == "increased"


def test_relation_below_limit_is_all_unknown(tmp_path):
    a, p = made_up()
    B = [dict(r) for r in p]
    for r in B[::3]:
        if r["time"] != "unknown":
            r["time"] = "9 mo after surgery"
    rep, gold = s.score(write(tmp_path / "a", a, p), write(tmp_path / "b", a, B))
    assert rep["time"]["kappa"] < 0.8 and not rep["time"]["usable"]
    assert set(gold["time"].values()) == {"unknown"}
    assert rep["polarity"]["usable"] and set(gold["polarity"].values()) != {"unknown"}


def test_one_disagreement_becomes_unknown_only_there(tmp_path):
    a, p = made_up()
    B = [dict(r) for r in p]
    assert B[0]["polarity"] == "increased"
    B[0]["polarity"] = "decreased"
    rep, gold = s.score(write(tmp_path / "a", a, p), write(tmp_path / "b", a, B))
    assert rep["polarity"]["usable"]
    assert gold["polarity"]["9000", "0_0"] == "unknown" and gold["polarity"]["9001", "1_0"] == "decreased"


def test_outside_the_sample_pass_a_is_gold(tmp_path):
    a, p = made_up()
    inside = {str(9000 + i) for i in range(20)}
    keep = lambda rows: [dict(r) for r in rows if r["pmcid"] in inside]
    A, B = write(tmp_path / "a", a, p), write(tmp_path / "b", keep(a), keep(p))
    rep, gold = s.score(A, B, inside)
    assert rep["polarity"]["items"] == 40 and len(gold["polarity"]) == 80
    last = [r for r in p if r["pmcid"] == "9039"]
    assert [gold["polarity"]["9039", r["prompt"]] for r in last] == [r["polarity"] for r in last]
    with pytest.raises(AssertionError, match="different items"):
        s.score(A, B)


def test_arm_numbers_carry_no_meaning(tmp_path):
    a, p = made_up()
    swap = {"A1": "A2", "A2": "A1", "A3": "A3"}
    rep, _ = s.score(write(tmp_path / "a", a, p), write(tmp_path / "b", [dict(r, arm=swap[r["arm"]]) for r in a], p))
    assert rep["arm"]["agreement"] == 1


def test_values():
    t = s.time_value
    assert t("12 mo after start") == t("1 y after start") and t("14 d after start") == t("2 wk after start")
    assert t("2 h after surgery; 1 d after surgery") == t("24 h after surgery; 2 h after surgery")
    assert t("0-28 d after start") != t("28 d after start") and t("4 wk after start") != t("4 wk after end")
    for bad in ("4 weeks", "4 wk", "28-0 d after start", ""):
        with pytest.raises(AssertionError):
            t(bad)
    r = s.receives_value
    assert s.same_receives(r("Drug X; placebo"), r("placebo; oral drug X")) and not s.same_receives(r("drug x"), r("drug y"))
    assert s.same_evidence(("1", ((5, 9),)), ("1", ((8, 20),))) and not s.same_evidence(("1", ((5, 9),)), ("1", ((9, 20),)))
    assert not s.same_evidence(("1", ((5, 9),)), ("2", ((5, 9),)))


@pytest.mark.parametrize("change", [{"time": "4 weeks"}, {"contrast": "yes"}, {"contrast_at": ""}, {"evidence": ""},
                                    {"polarity": "lower"}, {"contrast": "false"}])
def test_bad_rows_are_refused(tmp_path, change):
    a, p = made_up()
    assert p[0]["contrast"] == "true"
    p[0].update(change)
    with pytest.raises(AssertionError):
        write(tmp_path / "a", a, p)


def test_command(tmp_path):
    a, p = made_up()
    write(tmp_path / "a", a, p), write(tmp_path / "b", a, p)
    fam = tmp_path / "articles.tsv"
    fam.write_text("pmcid\tin_sample\tstatus\n" + "".join(f"{9000 + i}\t1\tread\n" for i in range(40)))
    r = subprocess.run([sys.executable, HERE + "/trial_score.py", "ei", "--a", tmp_path / "a", "--b", tmp_path / "b",
                        "--families", fam, "--out", tmp_path / "g.json"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.count("usable") == 7, r.stderr


def test_viewer_offsets_point_into_the_file(tmp_path, capsys):
    import view
    x = '<?xml version="1.0"?><article><body><p>Pain was <italic>lower</italic> with X (p &lt; 0.05).</p><p>Übel &amp; more</p></body></article>'
    (tmp_path / "t.xml").write_text(x, encoding="utf-8")
    f = str(tmp_path / "t.xml")
    view.main([f, "find", "was lower with x (p < 0.05)"])
    at = capsys.readouterr().out.split(":")[0]
    s, e = map(int, at.split("-"))
    assert x[s:e] == "was <italic>lower</italic> with X (p &lt; 0.05)"
    view.main([f, "show", at])
    assert capsys.readouterr().out.strip() == "was lower with X (p < 0.05)"
    view.main([f])
    out = capsys.readouterr().out.splitlines()
    assert len(out) == 2 and out[1] == f"[{x.index('Übel')}] Übel & more"


def test_book_records_are_dated(monkeypatch):
    import screen_later as sl
    book = ("<PubmedArticleSet><PubmedBookArticle><BookDocument><PMID>7</PMID><Book><PubDate><Year>2006</Year></PubDate></Book>"
            "{}</BookDocument><PubmedBookData><History><PubMedPubDate PubStatus='entrez'><Year>2025</Year><Month>1</Month>"
            "<Day>14</Day></PubMedPubDate></History></PubmedBookData></PubmedBookArticle></PubmedArticleSet>")
    monkeypatch.setattr(sl, "fetch", lambda *a: book.format("").encode())
    assert sl.pubmed(["7"])["7"]["first"] == "2006-01-01"
    own = "<ContributionDate><Year>2024</Year><Month>Mar</Month><Day>26</Day></ContributionDate>"
    monkeypatch.setattr(sl, "fetch", lambda *a: book.format(own).encode())
    assert sl.pubmed(["7"])["7"]["first"] == "2024-03-26"
    with pytest.raises(AssertionError, match="left out"):
        sl.pubmed(["7", "8"])


def test_later_sheets(tmp_path):
    """Registry arm numbers are compared directly, blank rows are skipped, and B's rows carry none of A's values."""
    import build_later_packets as lp
    global PROMPTS
    a, p = made_up()
    p = [dict(r, registry_outcome=f"O{i % 3 + 1}") for i, r in enumerate(p)]
    old, PROMPTS = PROMPTS, lp.LATER
    try:
        blank = {c: "" for c in lp.LATER}
        A = write(tmp_path / "a", a, p + [dict(blank, pmcid="9000", prompt="unused")])
        swap = {"A1": "A2", "A2": "A1", "A3": "A3"}
        B = write(tmp_path / "b", [dict(r, arm=swap[r["arm"]]) for r in a], p)
        with pytest.raises(AssertionError, match="half-filled"):
            write(tmp_path / "c", a, p + [dict(blank, pmcid="9000", prompt="unused", time="none")])
    finally:
        PROMPTS = old
    assert ("9000", "unused") not in A["prompts"]
    rep, _ = s.score(A, B, registry_arms=True)
    assert not rep["arm"]["usable"] and rep["registry_outcome"]["usable"]
    ba, bp = lp.blind([r for r in a if r["pmcid"] == "9000"], [dict(r, note="secret") for r in p if r["pmcid"] == "9000"])
    assert {k for r in ba for k in r} == {"pmcid", "string_id", "string"}
    assert {k for r in bp for k in r} == {"pmcid", "prompt", "outcome", "int", "cmp"}
    name = {r["string_id"]: r["string"] for r in ba}
    assert all(name[r["int"]] == "made-up 0" and name[r["cmp"]] == "made-up 1" for r in bp)


def test_reader_format_check(tmp_path, capsys):
    a, p = made_up(4)
    write(tmp_path / "a", a, p)
    (tmp_path / "a" / "texts").mkdir()
    for i in range(4):
        (tmp_path / "a" / "texts" / f"PMC{9000 + i}.txt").write_text("x" * 150)
    s.check_folder(str(tmp_path / "a"))
    assert "12 strings and 8 prompts" in capsys.readouterr().out
    (tmp_path / "a" / "texts" / "PMC9000.txt").write_text("x" * 149)
    with pytest.raises(AssertionError, match="outside the text"):
        s.check_folder(str(tmp_path / "a"))
