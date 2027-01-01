from xml.etree import ElementTree as ET
import os,sys,zipfile,pathlib
for name in ("plain","pages"):
    file=pathlib.Path(os.environ["RUNNER_TEMP"])/(name+".docx")
    with zipfile.ZipFile(file) as archive:
        assert archive.testzip() is None
        data = archive.read("word/document.xml")
        assert b"InvoiceStart" in data and b"InvoiceEnd" in data
        try:
            content = ET.fromstring(data)
        except ET.ParseError as error:
            print("DOCX_XML",name,"invalid",repr(error),"formfeeds",data.count(b"\x0c"))
            assert name=="pages" and sys.argv[1]=='base' and b"\x0c" in data
        else:
            assert name=="plain" or sys.argv[1]=='candidate'
            text="".join(content.itertext())
            assert text.index("InvoiceStart")<text.index("InvoiceEnd")
            assert text.count("Receipt summary")==130
            print("DOCX_XML",name,"valid, 130 rows and both markers")
            for part in archive.namelist():
                if part.endswith(".xml") or part.endswith(".rels"):
                    ET.fromstring(archive.read(part))
