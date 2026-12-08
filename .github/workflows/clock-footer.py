import datetime
import os
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile

root = Path(os.environ["RUNNER_TEMP"])
utc = datetime.timezone.utc
start, finish = (datetime.datetime.fromtimestamp(int(t), utc) for t in sys.argv[1:3])
w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
r = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
for variant in ("disabled", "default"):
    with ZipFile(root / (variant + ".docx")) as archive:
        body = ET.fromstring(archive.read("word/document.xml"))
        assert "Quarterly report reference 4287" in "".join(body.itertext())
        ref = body.find(f".//{w}sectPr/{w}footerReference").attrib[r + "id"]
        links = ET.fromstring(archive.read("word/_rels/document.xml.rels"))
        part = next(link.attrib["Target"] for link in links if link.attrib["Id"] == ref)
        footer = ET.fromstring(archive.read("word/" + part))
        runs = [node.text for node in footer.iter(w + "t")]
        assert "Finance operations" in runs, runs
        dates = [v for v in runs if v and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", v)]
        print(variant, "footer", runs, "allowed UTC interval", start, finish, flush=True)
        if variant == "disabled":
            assert not dates and runs == ["Finance operations"], runs
        else:
            assert len(dates) == 1, runs
            stamp = datetime.datetime.fromisoformat(dates[0].replace("Z", "+00:00"))
            assert start <= stamp <= finish, f"attachment generation time {stamp} outside {start} .. {finish}"
