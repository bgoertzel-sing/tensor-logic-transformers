"""Finds base + adjunct against the same base in the filtered registry arms, by ingredient sets.
usage: python3 contrasts.py <extracts dir> <out.tsv>"""
import json, re, sys
ING = {k: re.compile(v, re.I) for k, v in {
 "sumatriptan": r"sumatrip|imitrex|imigran|treximet|trexima", "naproxen": r"napro[xs]|aleve|flanax|treximet|trexima",
 "rizatriptan": r"rizatrip|maxalt|axs-?07", "meloxicam": r"meloxicam|axs-?07", "zolmitriptan": r"zolmitrip|zomig",
 "naratriptan": r"naratrip|amerge", "almotriptan": r"almotrip|axert", "eletriptan": r"eletrip|relpax",
 "frovatriptan": r"frovatrip|frova", "acetaminophen": r"acet[ao]minoph|paracetamol|apap\b|tylenol|excedrin",
 "aspirin": r"\baspirin|acetylsalic|excedrin|\bASA\b", "caffeine": r"caffein|excedrin", "ibuprofen": r"ibuprof|advil|motrin",
 "diclofenac": r"diclofenac", "ketorolac": r"ketorolac|toradol", "dexketoprofen": r"dexketoprof",
 "ketoprofen": r"(?<!dex)ketoprof", "indomethacin": r"indomet", "celecoxib": r"celecox", "rofecoxib": r"rofecox",
 "tolfenamic acid": r"tolfenam", "metamizole": r"metamiz|dipyrone", "metoclopramide": r"metoclopr|reglan",
 "domperidone": r"domperid", "prochlorperazine": r"prochlorp|compazine", "promethazine": r"prometh",
 "chlorpromazine": r"chlorprom", "droperidol": r"droperid", "haloperidol": r"haloperid", "ondansetron": r"ondans",
 "dexamethasone": r"dexameth", "methylprednisolone": r"methylpred|depo-?med", "prednisone": r"predniso(?:ne|lone)\b",
 "diphenhydramine": r"diphenhyd|benadryl", "magnesium": r"magnesium|mgso4", "valproate": r"valpro",
 "ergotamine": r"(?<!dihydro)ergotamin", "dihydroergotamine": r"dihydroergot|\bdhe\b", "naltrexone": r"naltrex",
 "telcagepant": r"telcagep|mk-?0974", "ubrogepant": r"ubrogep|ubrelvy|mk-?1602", "rimegepant": r"rimegep|bhv-?3000|nurtec",
 "atogepant": r"atogep", "zavegepant": r"zavegep", "lasmiditan": r"lasmid", "ketamine": r"ketamin", "propofol": r"propofol",
 "lidocaine": r"lidoca", "bupivacaine": r"bupiv", "THC": r"\bthc\b|tetrahydrocan|dronabinol", "CBD": r"\bcbd\b|cannabidiol",
 "gabapentin": r"gabapen", "trimebutine": r"trimebut", "riboflavin": r"riboflav", "melatonin": r"melaton",
 "ginger": r"ginger", "isometheptene": r"isomethep", "tramadol": r"tramad", "clorazepate": r"cloraz",
 "mk-3207": r"mk-?3207", "propranolol": r"propranol", "topiramate": r"topiram", "montelukast": r"montelu",
 "simvastatin": r"simvast", "vitamin D": r"vitamin d|cholecalc",
 # added in D9
 "triamcinolone": r"triamcin|kenalog", "butalbital": r"butalb|fioric", "hydroxyzine": r"hydroxyz", "CoQ10": r"q10",
 "opioid": r"codein|hydrocod|oxycod|morphin|hydromorph|meperid|butorph|nalbuph", "amitriptyline": r"amitrip",
 "feverfew": r"feverfew|partheni", "flunarizine": r"flunariz", "benzodiazepine": r"azepam|midazol",
 "other NSAID": r"flurbip|mefenam|nimesul|piroxic|etoricox|lornox"}.items()}
PLC = re.compile(r"placebo|sham|vehicle|matching|dummy", re.I)


def sets(a, other):
    """(ingredients by intervention names, by label, by label + description + names + synonyms) of one arm."""
    parts = [x.split(": ", 1)[-1] for x in a["ints"]]
    s = set()
    for x in parts:
        if PLC.search(x) and not re.search(r"\+|\bplus\b|\band\b", x, re.I):
            continue
        s |= {k for k, r in ING.items() if r.search(x)}
    lab = {k for k, r in ING.items() if r.search(a["label"] or "") and not PLC.search(a["label"] or "")}
    full = " ; ".join([a["label"] or "", a["desc"]] + [x + " " + other.get(x, "") for x in parts])
    full = re.sub(r"[^;.,|]*\b(placebo|matching|dummy|rescue|sham)\b[^;.,|]*", " ", full, flags=re.I)
    return s, lab, {k for k, r in ING.items() if r.search(full)}


def main(ext, out):
    rows, blank = [], []
    for l in open(ext + "/ctgov.jsonl"):
        r = json.loads(l)
        S, W = [], []
        other = {i["name"]: " ".join(i["other"]) for i in r["ints"]}
        for a in r["arms"]:
            s, lab, wide = sets(a, other)
            W.append(wide)
            S.append((lab or s) if len(lab) >= len(s) or (lab and lab < s and len(r["arms"]) > 1) else s)
        if len(r["arms"]) >= 2 and not any(S):
            blank.append(r["id"])
        pairs = sorted({(tuple(sorted(b)), tuple(sorted(a - b))) for X in (S, W) for a in X for b in X if b and b < a})
        if pairs:
            m = [o["m"] + " @" + o["t"] for o in r["outcomes"]]
            pf = [x for x in m if re.search(r"pain[- ]?free|pain freedom|headache[- ]?free|no (headache |migraine )?pain|absence of (headache |migraine )?pain", x, re.I)]
            sus = [x for x in pf if re.search(r"sustain|24", x, re.I)]
            rows.append([r["id"], str(r["enrollment"].get("count", "")), str(len(pf)), str(len(sus)),
                         "; ".join("+".join(b) + " <- " + "+".join(d) for b, d in pairs), " | ".join((a["label"] or "")[:50] for a in r["arms"])])
    rows.sort(key=lambda x: (-int(x[2] != "0"), x[0]))
    open(out, "w").write("\n".join("\t".join(x) for x in rows) + "\n")
    print("records with a contrast", len(rows), "| >=2 arms, no known ingredient in any arm:", len(blank))


main(sys.argv[1], sys.argv[2])
