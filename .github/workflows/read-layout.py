from pathlib import Path
import os
import xml.etree.ElementTree as ET
from zipfile import ZipFile

root = Path(os.environ["RUNNER_TEMP"])
with ZipFile(root / "runbook.docx") as doc:
    x = ET.fromstring(doc.read("word/document.xml"))
    content = "".join(x.itertext())
    for marker in ("pipeline:", "mode: literal", "label: A & B", "north-route", "south-route"):
        assert marker in content, marker
rows = (root / "runbook.txt").read_text().splitlines()
print("Rendered page:", repr(rows), flush=True)
lines = [line.strip() for line in rows]
assert "Runbook example" in lines and "End of report" in lines, lines
assert "Ordinary prose continues here." in lines, lines
for row in ("```yaml", "pipeline:", "mode: literal", "label: A & B", "```", "north-route", "south-route"):
    assert row in lines, f"{row!r} is not on a separate line in the rendered report"
assert lines.index("pipeline:") < lines.index("mode: literal") < lines.index("label: A & B")
assert lines.index("north-route") + 1 == lines.index("south-route")
