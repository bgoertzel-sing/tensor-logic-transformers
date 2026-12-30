"""Read a packet text with character offsets (0-based, end not included). Needs Python 3 only.

  python3 view.py FILE                    whole text, each line or paragraph with its start offset
  python3 view.py FILE find WORDS         every place WORDS occur (any case, any spacing), with offsets and context
  python3 view.py FILE show START-END     the exact passage, to check a pointer

Offsets always count characters of the file as stored (UTF-8). For .xml files the tags are hidden on screen, but the
offsets still point into the XML file.
"""
import html, re, sys

BLOCK = re.compile(r"</?(?:[\w.-]+:)?(?:p|title|article-title|sec|tr|caption|abstract|body|label|list-item|table-wrap|fig|ref|kwd)\b")


def read(fp):
    return open(fp, encoding="utf-8", newline="").read()


def visible(raw, xml):
    """[(shown character, start, end)]: start and end are offsets in the file."""
    if not xml:
        return [(c, i, i + 1) for i, c in enumerate(raw)]
    out = []
    for m in re.finditer(r"<!--.*?-->|<\?.*?\?>|<!\[CDATA\[|\]\]>|<[^>]*>|&#?\w+;|[^<&]|[<&]", raw, re.S):
        s = m.group(0)
        if len(s) > 1 and s[0] == "<":
            if BLOCK.match(s):
                out.append(("\n", m.start(), m.start()))
            elif re.match(r"</?(?:td|th)\b", s):
                out.append((" ", m.start(), m.start()))
        elif s != "]]>":
            out += [("\n" if c == "\r" else c, m.start(), m.end()) for c in (html.unescape(s) if s[0] == "&" else s)]
    return out


def find(v, words):
    t = "".join(c for c, _, _ in v)
    pat = r"\s+".join(re.escape(w) for w in words.split())
    return t, [(m.start(), m.end()) for m in re.finditer(pat, t, re.I)]


def main(a):
    raw = read(a[0])
    v = visible(raw, a[0].endswith(".xml"))
    if len(a) == 1:
        line = []
        for x in v + [("\n", 0, 0)]:
            if x[0] != "\n":
                line.append(x)
                continue
            s = "".join(c for c, _, _ in line)
            if s.strip():
                print(f"[{line[len(s) - len(s.lstrip())][1]}] {' '.join(s.split())}")
            line = []
    elif a[1] == "find":
        t, hits = find(v, " ".join(a[2:]))
        for s, e in hits:
            print(f"{v[s][1]}-{v[e - 1][2]}: ...{' '.join(t[max(0, s - 150):e + 150].split())}...")
    elif a[1] == "show":
        s, e = map(int, a[2].split("-"))
        assert 0 <= s < e <= len(raw), "outside the text"
        print("".join(c for c, x, y in v if s <= x and y <= e and x < y))


if __name__ == "__main__":
    main(sys.argv[1:])
