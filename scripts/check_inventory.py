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
    rows = list(source_rows())
    tracker = (DOCS / "IMPLEMENTATION_STATUS.md").read_text(encoding="utf-8")
    actual = []
    for line in tracker.splitlines():
        if line.startswith("### Module "):
            actual.append(("module", line[4:]))
        elif match := re.fullmatch(r"\| (\d+\.\d+) \| (.+) \| (P[012]) \| (Planned|In progress|Implemented|Tested|Deferred) \|", line):
            actual.append(("feature", *match.groups()[:3]))
    if rows != actual or len(rows) != 128 or sum(row[0] == "module" for row in rows) != 14:
        raise SystemExit("Tracker differs from approved 14-module, 114-entry inventory")
    print("14 modules and 114 feature IDs, titles and priorities match the source.")


if __name__ == "__main__":
    main()
