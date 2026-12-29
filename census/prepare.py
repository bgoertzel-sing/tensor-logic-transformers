"""Collect the count's inputs in the evidence folder (run once; needs the EI 2.0 checkout for the article texts).

  python3 prepare.py <EI annotations folder> <census evidence folder>
firstShown is computed exactly as in lemma1.py (worker.protocosmopopos) and stored, so a rerun needs no article text.
"""
import csv, json, os, re, shutil, sys
from rxnav import EV

csv.field_size_limit(10**9)
norm = lambda s: re.sub(r"\s+", " ", s.strip().lower())
ann, cen = sys.argv[1:3]
I = EV + "/inputs"
os.makedirs(I, exist_ok=True)
shutil.copy(ann + "/prompts_merged.csv", I)
for f in ["out_rev2/ei_prompt_majority.json", "out_rev2/ids.json", "out_rev2/families_primary.json",
          "out_rev2/pubmed_records.json", "out_rev3/linked_pubmed_uncapped.json", "out_rev3/lemma1_train75.json"]:
    shutil.copy(f"{cen}/census/{f}", I)
txt, first = {}, {}
for p in csv.DictReader(open(I + "/prompts_merged.csv", newline="", encoding="utf-8")):
    pmc = p["PMCID"]
    if pmc not in txt:
        fp = f"{ann}/txt_files/PMC{pmc}.txt"
        txt[pmc] = norm(open(fp, errors="ignore").read()) if os.path.exists(fp) else ""
    a, b = txt[pmc].find(norm(p["Intervention"])), txt[pmc].find(norm(p["Comparator"]))
    first[p["PromptID"]] = None if a < 0 or b < 0 else ("int" if a <= b else "cmp")
json.dump(first, open(I + "/first_shown.json", "w"), sort_keys=True)
print("inputs ready:", sorted(os.listdir(I)))
