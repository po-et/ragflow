from pathlib import Path
import sys,os,zipfile,json
from xml.etree import ElementTree as ET
tmp=Path(os.environ["RUNNER_TEMP"])
if sys.argv[1]=="stage":
    p=Path('internal/agent/component/message_export_test.go')
    s=p.read_text()
    old=r'| K | V |\n|---|---|\n| a | 1 |'
    anchor='// XLSX workbooks are ZIP archives and start with the PK magic.'
    samples={"reference":"[ref]: /url \"description\nSKU | Amount\n--- | ---\nA | 125\n\"\n\nSee [ref].","indent":"Intro:\n    SKU | Amount\n    --- | ---\n    A | 125","title":"Table 1: Sales\n| A | B |\n|---|---|\n| X | 1 |\nTable 2: Costs | USD\n| C | D |\n|---|---|\n| Y | 2 |","valid":"## Sales\n\nSKU | Amount\n--- | ---\n    X | 25\nY | 35","tab":"Intro:\nSKU | Amount\n\t--- | ---\nA | 125"}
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
        if case=='title':
            correct=list(values)==['Table 1 Sales','Table 2 Costs | USD'] and values['Table 2 Costs | USD']['B2']=='2'
        elif case=='valid':
            correct=values['Sales']['B2']=='25' and values['Sales']['B3']=='35'
        else:
            correct=values=={'Data':{'A1':md}}
        print("CHECK",case,correct,flush=True)
        if not correct: failed.append(case)
    print("MISMATCHES",failed)
    assert failed==(['reference','indent','title','tab'] if mode=='base' else [])
