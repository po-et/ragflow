from pathlib import Path
import sys,os,zipfile,json
from xml.etree import ElementTree as ET
tmp=Path(os.environ["RUNNER_TEMP"])
if sys.argv[1]=="stage":
    p=Path('internal/agent/component/message_export_test.go')
    s=p.read_text()
    old=r'| K | V |\n|---|---|\n| a | 1 |'
    anchor='// XLSX workbooks are ZIP archives and start with the PK magic.'
    md="## Control\n\n| SKU | Amount |\n| --- | ---: |\n| A | 100 |\n\n## Codes\n\nSKU |\n--- |\nX |\nY |\n\n## Short\n\nSKU | Amount\n--- | ---\nA | 1\n | 125\nC | 3\nD | 4\n\n## Inline\n\nSKU | Amount\n--- | ---\nA | 8\n```B``` | 17\nC | 19"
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
        assert values['Control']['B2']=='100'
        if sys.argv[1]=='base':
            assert 'Codes' not in values
            assert '125' not in values['Short'].values()
            assert '19' not in values['Inline'].values()
        else:
            assert list(values)==['Control','Codes','Short','Inline']
            assert values['Codes']=={'A1':'SKU','A2':'X','A3':'Y'}
            assert values['Short']=={'A1':'SKU','B1':'Amount','A2':'A','B2':'1','A3':'125','A4':'C','B4':'3','A5':'D','B5':'4'}
            assert values['Inline']['B3']=='17' and values['Inline']['B4']=='19'
