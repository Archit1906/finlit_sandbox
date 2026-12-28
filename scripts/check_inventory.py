"""Check original IDs and labels, active roadmap priorities and archived source priorities."""
import re
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def source_rows():
    with ZipFile(DOCS / "COMPLETE_FEATURE_LIST.docx") as archive:
        document = ElementTree.fromstring(archive.read("word/document.xml"))
    for paragraph in document.findall(".//{*}p"):
        title = "".join(node.text or "" for node in paragraph.findall(".//{*}t"))
        if re.fullmatch(r"Module \d+: .+", title):
            yield ("module", title)
        elif match := re.fullmatch(r"(\d+\.\d+) (.+) — (P[012])", title):
            yield ("feature", *match.groups())


# Approved roadmap, independent of technical phase numbering.
ROADMAP = {
    "P0": "1.1 1.2 1.3 1.4 2.1 2.2 2.3 2.4 2.6 2.7 3.1 3.2 3.4 3.5 3.6 4.1 4.2 4.3 4.4 4.5 5.1 5.3 5.6 6.1 6.2 6.6 7.1 7.2 7.3 7.5 8.1 8.2 8.5 9.1 11.2 11.7 12.1 12.3 12.4 13.1 13.2 13.3 13.4 13.6 13.7 13.10".split(),
    "P1": "1.6 2.5 3.3 3.7 4.6 4.7 4.8 5.4 5.5 6.3 6.4 7.4 7.6 8.3 8.6 9.2 9.3 9.4 11.1 11.3 11.4 11.6 12.2 13.5 13.8 13.9 13.11 13.12 13.13 13.14".split(),
    "P2": "4.9 4.10 6.5 8.4 9.5 11.5 11.8 12.5 12.6 12.7 12.8 12.9 13.15 13.16".split(),
}


def main():
    source = list(source_rows())
    retired = {"1.5", "5.2"} | {f"10.{i}" for i in range(1, 7)} | {f"14.{i}" for i in range(1, 17)}
    counts = {1: 5, 2: 7, 3: 7, 4: 10, 5: 5, 6: 6, 7: 6, 8: 6, 9: 5, 11: 8, 12: 9, 13: 16}
    priorities = {key: tier for tier, keys in ROADMAP.items() for key in keys}
    if ([len(ROADMAP[t]) for t in ("P0", "P1", "P2")] != [46, 30, 14]
            or len(priorities) != 90 or set(priorities) & retired):
        raise SystemExit("Duplicate, retired or missing roadmap IDs")
    active, archived = [], []
    for row in source:
        if row[0] == "module":
            if int(row[1].split()[1].rstrip(":")) in counts:
                active.append(row)
        elif row[1] in retired:
            archived.append(row)
        else:
            active.append((*row[:3], priorities.get(row[1])))
            counts[int(row[1].split(".")[0])] -= 1
    if {r[1] for r in active if r[0] == "feature"} != priorities.keys():
        raise SystemExit("Roadmap IDs differ from active source IDs")
    if len(source) != 128 or len(archived) != 24 or any(counts.values()):
        raise SystemExit("Unexpected source inventory or module distribution")
    for name, expected in [("IMPLEMENTATION_STATUS", active), ("PHASE_4_8_MANIFEST", archived)]:
        actual = []
        for line in (DOCS / f"{name}.md").read_text(encoding="utf-8").splitlines():
            if line.startswith("### Module "):
                actual.append(("module", line[4:]))
            elif match := re.fullmatch(r"\| (\d+\.\d+) \| (.+) \| (P[012]) \| (Planned|In progress|Implemented|Tested|Deferred) \|", line):
                actual.append(("feature", *match.groups()[:3]))
        if actual != expected:
            raise SystemExit(f"{name} differs from approved scope")
    print("12 active modules, 90 retained features (46 P0, 30 P1, 14 P2) and 24 retired IDs match all 114 source entries.")


if __name__ == "__main__":
    main()
