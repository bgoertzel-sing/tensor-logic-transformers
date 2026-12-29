"""Tables of the designed challenge panel (amendment F32), always beside the natural result. Computes no new count.

  python3 panel_tables.py      reads results_panel/panel.json and handcheck.json, writes results_panel/TABLES.md
"""
import json, os
import count as c

HERE = os.path.dirname(os.path.abspath(__file__)) + "/results_panel"
R, H = json.load(open(HERE + "/panel.json")), json.load(open(HERE + "/handcheck.json"))
M = json.load(open(c.EV + "/mapping.json"))
TITLE = {k: n for v in M["drugs"].values() for k, n in v["atc4"]}
P, N = R["panel"], R["natural"]
total = sum(x["queries"] for x in P["rules_differ"].values())
o = ["# Designed challenge panel beside the natural result (written by panel_tables.py)", "",
     "The panel is built on purpose; its numbers are not a natural frequency. Counts are measured, picks are calculated.", "",
     "## Training side", "", "| | Designed challenge panel | Natural (protocol split) | Bar |", "|---|---|---|---|",
     f"| Families | {P['train_families']} | {N['train_families']} | |"]
for k, t in (("families", "Families asked a class question"), ("queries", "Class queries"), ("gold_empty", "Empty answers"),
             ("gold_single", "Single answers"), ("gold_multiple", "Multiple answers")):
    o.append(f"| {t} | {P['class_question'][k]} | {N['class_question'][k]} | {R['bar'].get(k, '')} |")
o += [f"| Classes in the roster | {P['roster']} | {N['roster']} | |", f"| Too thin by the bar | {P['too_thin']} | {N['too_thin']} | |",
      "", "## Training errors of the four class rules (inexact queries / families)", "",
      "| Rule | Kind | Steps | Designed challenge panel | Natural |", "|---|---|---|---|---|"]
for r, e in sorted(P["errors"].items(), key=lambda x: (x[1]["steps"], x[0])):
    n = N["errors"][r]
    o.append(f"| `{r}` | {e['rule']} | {e['steps']} | {e['inexact']} / {e['families']} | {n['inexact']} / {n['families']} |")
o += ["", "## Held-out disagreement between equally fitting rules (queries / families)", "",
      "| Shift | All class queries | Designed challenge panel | Natural | Hand-checked on the panel | Real combined treatment |", "|---|---|---|---|---|---|"]
f = lambda x: f"{x.get('queries', 0)} / {x.get('families', 0)}"
for s, h in P["heldout"].items():
    n, b = N["heldout"][s], H["by_shift"].get(s, {})
    o.append(f"| {s} | {h['queries']} / {h['families']} | {h['disagree']} / {h['families_disagree']} | {n['disagree']} / "
             f"{n['families_disagree']} | {f(b.get('checked', {}))} | {f(b.get('real', {}))} |")
s3 = lambda r, k: sum(x[k] for x in r["heldout"].values())
b = H["by_shift"]["all"]
o.append(f"| all | {s3(P, 'queries')} / {s3(P, 'families')} | {s3(P, 'disagree')} / {s3(P, 'families_disagree')} | {s3(N, 'disagree')} / "
         f"{s3(N, 'families_disagree')} | {f(b['checked'])} | {f(b['real'])} |")
o += ["", f"## Picks, and the pick's errors on the {total} held-out queries where the two rules differ", "",
      "Margin of the soft head = weight of the right rule minus weight of the broader one. On the panel all losses and prior "
      "strengths give the same weights. Natural column: cross-entropy at strength 0.1 and 1, then squared error at 0.1 and 1.", "",
      "| Weakness and breadth reading | Broader / right breadth | Hard: panel | Hard: natural | Soft: panel | Soft errors: panel | Soft: natural |",
      "|---|---|---|---|---|---|---|"]
for x, n in zip(P["picks"], N["picks"]):
    assert x["weakness"] == n["weakness"] and len({(s["pick"], s["margin"]) for s in x["soft"]}) == 1
    s, br = x["soft"][0], x["breadth"]
    show = lambda s: f"{s['pick']} ({s['margin']:+.3f})" if s["pick"] == "right" else f"**{s['pick']}, failure** ({s['margin']:+.3f})"
    o.append(f"| {x['weakness']} | {'' if br is None else format(br['broader'] / br['right'], '.3f')} | {x['hard']}, {x['hard_margin']} | "
             f"{n['hard']}, {n['hard_margin']} | {show(s)} | {0 if s['pick'] == 'right' else total} | {'; '.join(show(t) for t in n['soft'])} |")
o += ["", "The hard head's errors on those queries are 0 in every row.", "",
      "## Mixed-class arms removed from training, and the same kinds held out (arms / families)", "",
      "| Kind | Training (removed) | Held out (kept) |", "|---|---|---|"]
for k in ("mixed", "two classed drugs sharing no class", "classed drugs sharing some classes", "classed drug + unclassed drug", "classed drug + placebo", "unknown"):
    a, h = (R["arms"][w][k] for w in ("train", "held out"))
    o.append(f"| {k + (' (all kinds)' if k == 'mixed' else ' (not removed)' if k == 'unknown' else '')} | {a['arms']} / {a['families']} | {h['arms']} / {h['families']} |")
o += ["", "## Training queries about a class that is present, by class (queries / families)", "",
      "| ATC level-4 class | Name | Designed challenge panel | Natural |", "|---|---|---|---|"]
for k, v in sorted(N["per_class"].items(), key=lambda x: (-x[1][1], x[0])):
    p = P["per_class"].get(k, [0, 0])
    o.append(f"| {k} | {TITLE[k]} | {p[0]} / {p[1]} | {v[0]} / {v[1]} |")
open(HERE + "/TABLES.md", "w", encoding="utf-8").write("\n".join(o) + "\n")
print("TABLES.md written,", len(N["per_class"]), "classes")
