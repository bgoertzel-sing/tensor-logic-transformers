"""Read a packet text with character offsets (0-based, end not included). Needs Python 3 only.

  python3 view.py FILE                    whole text, each line with its start offset
  python3 view.py FILE find WORDS         every place WORDS occur (any case, any spacing), with offsets and context
  python3 view.py FILE show START-END     the exact passage, to check a pointer
"""
import re, sys


def read(fp):
    return open(fp, encoding="utf-8", newline="").read()


def find(t, words):
    pat = r"\s+".join(re.escape(w) for w in words.split())
    return [(m.start(), m.end()) for m in re.finditer(pat, t, re.I)]


def main(a):
    t = read(a[0])
    if len(a) == 1:
        i = 0
        for line in t.splitlines(True):
            if line.strip():
                print(f"[{i}] {line.rstrip()}")
            i += len(line)
    elif a[1] == "find":
        for s, e in find(t, " ".join(a[2:])):
            print(f"{s}-{e}: ...{' '.join(t[max(0, s - 150):e + 150].split())}...")
    elif a[1] == "show":
        s, e = map(int, a[2].split("-"))
        assert 0 <= s < e <= len(t), "outside the text"
        print(t[s:e])


if __name__ == "__main__":
    main(sys.argv[1:])
