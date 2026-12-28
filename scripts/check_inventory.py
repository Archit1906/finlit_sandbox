"""Compare tracker IDs, labels and priorities to the approved Word inventory."""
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


def main():
    source = list(source_rows())
    retired = {"1.5", "5.2"} | {f"10.{i}" for i in range(1, 7)} | {f"14.{i}" for i in range(1, 17)}
    counts = {1: 5, 2: 7, 3: 7, 4: 10, 5: 5, 6: 6, 7: 6, 8: 6, 9: 5, 11: 8, 12: 9, 13: 16}
    active, archived = [], []
    for row in source:
        if row[0] == "module":
            if int(row[1].split()[1].rstrip(":")) in counts:
                active.append(row)
        elif row[1] in retired:
            archived.append(row)
        else:
            active.append(row)
            counts[int(row[1].split(".")[0])] -= 1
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
    print("12 active modules, 90 retained features and 24 retired IDs match all 114 source entries.")


if __name__ == "__main__":
    main()
