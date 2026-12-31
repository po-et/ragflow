from pathlib import Path
import sys,os,zipfile,json
from xml.etree import ElementTree as ET
tmp=Path(os.environ["RUNNER_TEMP"])
if sys.argv[1]=="stage":
    p=Path('internal/agent/component/message_export_test.go')
    s=p.read_text()
    old=r'| K | V |\n|---|---|\n| a | 1 |'
    anchor='// XLSX workbooks are ZIP archives and start with the PK magic.'
    samples={"alone":"Table Name: Metric | Amount\n--- | ---\n| - | - |\nA | 1","after":"## North\n\n| A | B |\n|---|---|\n| B | 10 |\n\n## South\n\nTable Name: Metric | Amount\n--- | ---\n| - | - |\nA | 1"}
    assert s.count(old)==s.count(anchor)==1 and '"os"' not in s
    s=s.replace('"'+old+'"','os.Getenv("XLSX_SAMPLE")').replace('import (','import (\n\t"os"',1)
    s=s.replace(anchor,'if err := os.WriteFile(os.Getenv("RUNNER_TEMP")+"/report.xlsx", blob, 0600); err != nil { t.Fatal(err) }\n\t'+anchor)
    (tmp/'samples.json').write_text(json.dumps(samples))
    (tmp/'invoice_test.go').write_text(s)
    (tmp/'message.json').write_text(json.dumps({'Replace':{str(p.resolve()):str(tmp/'invoice_test.go')}}))
else:
    import subprocess
    samples=json.loads((tmp/'samples.json').read_text())
    mode=sys.argv[1]
    failed=[]
    for case,md in samples.items():
        subprocess.run([str(tmp/'exercise'),'-test.run','^TestMessage_ExportAttachmentXlsx$','-test.v'],env=dict(os.environ,XLSX_SAMPLE=md),check=True)
        ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        with zipfile.ZipFile(tmp/'report.xlsx') as z:
            wb=ET.fromstring(z.read('xl/workbook.xml'))
            rels={r.attrib['Id']:r.attrib['Target'] for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))}
            shared=[]
            if "xl/sharedStrings.xml" in z.namelist():
                st = ET.fromstring(z.read("xl/sharedStrings.xml"))
                for item in st.findall("s:si",ns):
                    shared.append("".join(n.text or "" for n in item.findall(".//s:t",ns)))
            values={}
            for sheet in wb.findall('s:sheets/s:sheet',ns):
                name=sheet.attrib['name']
                path=rels[sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
                path=path[1:] if path.startswith('/') else 'xl/'+path
                x=ET.fromstring(z.read(path))
                cells={}
                for val in x.findall('.//s:c',ns):
                    txt=val.findtext('s:v',default='',namespaces=ns)
                    if val.get("t")=="s": txt=shared[int(txt)]
                    if val.get("t")=="inlineStr": txt="".join(n.text or "" for n in val.findall(".//s:t",ns))
                    if txt: cells[val.get('r')]=txt
                values[name]=cells
            print('MESSAGE_XLSX',json.dumps(values,ensure_ascii=False),flush=True)
        expected={'A1':'Table Name: Metric','B1':'Amount','A2':'-','B2':'-','A3':'A','B3':'1'}
        if case=='alone':
            assert list(values.values())==[expected],values
        else:
            assert list(values)==['North','South'] and values['North']['B2']=='10' and values['South']==expected
