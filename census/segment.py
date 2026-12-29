"""Turn an Evidence Inference intervention or comparator string into drug-name search terms. Reads no labels.

Negated parts ("without X", "no X") are dropped, combinations are split, doses, routes and trial words are removed.
"""
import html, re, unicodedata

NEG = re.compile(r"\b(?:no|not|without|never|non|instead of|rather than|prior to|before|after)\b[^,;+()]*")
SPLIT = re.compile(r"[+;,&:|]|(?<!\d)/|/(?!\d)|\b(?:plus|and|with|or|followed by|then|versus|vs|combined|combination|"
                   r"added to|in addition to|compared|on|in|of|for|to|by|via|from|at|per|as|who|receiving|received|"
                   r"given|containing|based)\b")
UNIT = (r"(?:mg|mcg|µg|μg|ug|g|kg|ml|l|dl|iu|u|units?|mmol|µmol|nmol|mol|meq|m2|m²|gy|cm|mm|h|hr|hrs|hours?|min|"
        r"minutes?|s|sec|days?|d|weeks?|wks?|wk|months?|years?|yrs?|times?|doses?|x|ppm|bid|tid|qd|kcal|mj)")
# a number joined to a letter, directly or by a hyphen, is part of a name (q10, b12, interleukin-2, alfa-2b)
DOSE = re.compile(r"(?<![a-z\d.,·])(?<![a-z]-)[<>≤≥~=]?\s*(?<![a-z\d.,·])(?<![a-z]-)\d[\d.,·\-–]*\s*(?:%|" + UNIT + r"\b)?(?:\s*/\s*(?:" + UNIT + r")\b)*")
# a dose glued to a long word ("simvastatin40 mg") is separated first
GLUED = re.compile(r"([a-z]{6,})(\d[\d.,]*\s*(?:mg|mcg|µg|μg|ug|g|ml|iu|%))(?![a-z])")
STOP = set("""a an the group groups arm arms treatment treatments treated therapy therapies regimen dose doses dosage low
high higher lower medium standard conventional single multiple double daily twice once weekly monthly every day days week
weeks month months year years hour hours minute minutes oral orally intravenous intravenously iv im sc po subcutaneous
subcutaneously intramuscular topical intranasal inhaled inhalation tablet tablets capsule capsules pill pills injection
injections infusion infusions bolus gel cream ointment spray patch drops solution suspension mg ml kg patients patient
subjects participants women men children alone only monotherapy combination early late delayed continuous intermittent
intervention control controls study trial drug medication administration administered use users long short term acting
pmdi dpi mdi nbsp first previously following release extended sustained modified immediate fixed i ii iii iv b.i.d t.i.d bid tid qd""".split())


def clean(s):
    s = unicodedata.normalize("NFKC", html.unescape(html.unescape(s))).lower()  # "&amp;nbsp;" is escaped twice
    return re.sub(r"\s+", " ", re.sub(r"[®™]|\((?:r|tm)\)", " ", s)).strip()


def terms(raw):
    s = clean(raw)
    inner = re.findall(r"[(\[]([^()\[\]]*)[)\]]", s)
    outer = re.sub(r"[(\[][^()\[\]]*[)\]]", " , ", s)
    out = []
    for k, part in enumerate([outer] + inner):
        for x in SPLIT.split(NEG.sub(" , ", part)):
            x = GLUED.sub(r"\1 \2", x)
            x = DOSE.sub(" ", x)
            x = re.sub(r"\b([a-z]{5,})-([a-z]{5,})\b", r"\1|\2", x)
            for y in x.split("|"):
                w = [t.strip("-.'\"*") for t in re.findall(r"[^\s()\[\]]+", y)]
                w = [t for t in w if t and t not in STOP and re.search(r"[a-z]", t)]
                y = " ".join(w)
                if len(re.sub(r"[^a-z]", "", y)) >= (5 if k else 3) and y not in out:
                    out.append(y)
    return out
