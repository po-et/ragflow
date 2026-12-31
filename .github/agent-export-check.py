from pathlib import Path
import sys,os,zipfile,json
from xml.etree import ElementTree as ET
tmp=Path(os.environ["RUNNER_TEMP"])
if sys.argv[1]=="stage":
    p=Path('internal/agent/component/message_export_test.go')
    s=p.read_text()
    old=r'| K | V |\n|---|---|\n| a | 1 |'
    anchor='// XLSX workbooks are ZIP archives and start with the PK magic.'
    md="## Quote\n\n| SKU | Amount |\n| --- | --- |\n| A | 100 |\n> Note | not a record\n\n## List\n\nSKU | Amount\n--- | ---\nA | 150\n- Note | not a record\n\n## Short\n\nSKU | Amount\n--- | ---\nA | 1\nB\nC | 3\nD | 4\n\n## Sample\n\n```\n    ```\nSKU | Amount\n--- | ---\nA | 999\n```\n\n    ~~~\n\n## Real\n\nSKU | Amount\n--- | ---\nQ | 73"
    assert s.count(old)==s.count(anchor)==1 and '"os"' not in s
    s=s.replace(old,json.dumps(md)[1:-1]).replace('import (','import (\n\t"os"',1)
    s=s.replace(anchor,'if err := os.WriteFile(os.Getenv("RUNNER_TEMP")+"/report.xlsx", blob, 0600); err != nil { t.Fatal(err) }\n\t'+anchor)
    (tmp/'report.md').write_text(md)
    (tmp/'invoice_test.go').write_text(s)
    (tmp/'message.json').write_text(json.dumps({'Replace':{str(p.resolve()):str(tmp/'invoice_test.go')}}))
else:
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
        assert values["Quote"]["B2"]=="100" and values["List"]["B2"]=="150"
        if sys.argv[1]=='base':
            assert values['Quote']['A3']=='> Note' and values['List']['A3']=='- Note'
            assert 'B' not in values['Short'].values()
            assert any('999' in v.values() for v in values.values()) and 'Real' not in values
        else:
            assert list(values)==['Quote','List','Short','Real']
            assert all('A3' not in values[s] for s in ['Quote','List'])
            assert values['Short']=={'A1':'SKU','B1':'Amount','A2':'A','B2':'1','A3':'B','A4':'C','B4':'3','A5':'D','B5':'4'}
            assert values['Real']['B2']=='73'
