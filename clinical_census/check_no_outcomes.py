"""Scripted check (acceptance 7): no result-like token on any line about a trial outside the paper's open set.
Scans every version of every file ever committed under clinical_census/ on this branch, the working files, and any
extra files or folders given as arguments (report, logs). Prints locations only, never the matched text. Exit 1 on a hit.
A pattern check can miss an outcome written in plain words; the exposure log and the filters are the other safeguards."""
import csv, os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TOK = re.compile(r"\d\s*%|\bp\s*[<>=\u2264\u2265]\s*0?\.\d|\bodds ratio\b.*\d|\brisk ratio\b.*\d|\b95 ?% ?CI|\b\d+\s*/\s*\d+\s*(patients|attacks|"
                 r"participants)|\bsignificantly (more|less|better|worse)|\b(more|less) effective\b|\bsuperior to\b|\bpain[- ]free (rate )?(was|were|in) \d", re.I)
NAME = re.compile(r"%\s*(injectable|topical|solution|lidoca|bupiv)|(lidocaine|bupivacaine|bupivicaine|THC|CBD|saline|chloride|HCl)[^|;]{0,12}\d\s*%", re.I)


def ids():
    new = set()
    for r in csv.DictReader(open(HERE + "/design_table.tsv"), delimiter="\t"):
        if r["status"] != "open":
            new |= set(re.findall(r"NCT\d{8}|\b\d{8}\b", " ".join((r["id"], r["linked"]))))
    return new


def scan(name, text, new, hits):
    for n, l in enumerate(text.split("\n"), 1):
        if any(i in l for i in new) and TOK.search(NAME.sub("", l)):
            hits.append(f"{name}:{n}")


def main(extra):
    new, hits, n = ids(), [], 0
    git = lambda *a: subprocess.run(["git", "-C", HERE, *a], capture_output=True, check=True).stdout
    seen = set()
    for c in git("log", "--format=%H", "--", ".").decode().split():
        for l in git("ls-tree", "-r", c, "--", ".").decode().split("\n"):
            if l and (b := l.split()[2]) not in seen:
                seen.add(b)
                scan(f"{c[:7]} {l.split(chr(9))[1]}", git("cat-file", "blob", b).decode("utf8", "replace"), new, hits)
    for root in [HERE, *extra]:
        for d, _, fs in (os.walk(root) if os.path.isdir(root) else [(os.path.dirname(root), [], [os.path.basename(root)])]):
            for f in fs:
                if "__pycache__" not in d and not f.endswith((".gz", ".pdf")):
                    n += 1
                    scan(os.path.join(d, f), open(os.path.join(d, f), errors="replace").read(), new, hits)
    canary = []
    scan("canary", f"{sorted(new)[0]} pain free 30% v 20%", new, canary)
    print(f"trials outside the open set: {len(new)}; committed blobs scanned: {len(seen)}; files scanned: {n}; canary caught: {bool(canary)}; hits: {len(hits)}")
    print("\n".join(hits[:40]))
    return 1 if hits or not canary else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
