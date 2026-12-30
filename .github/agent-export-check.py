from pathlib import Path
import sys,os,zipfile,json
from xml.etree import ElementTree as ET
tmp=Path(os.environ["RUNNER_TEMP"])
if sys.argv[1]=="stage":
    p=Path('internal/agent/component/message_export_test.go')
    s=p.read_text()
    old=r'| K | V |\n|---|---|\n| a | 1 |'
    anchor='// XLSX workbooks are ZIP archives and start with the PK magic.'
    md="## Sales\n\n| SKU | Amount |\n| --- | ---: |\n| A | 100 |\n\n## Refunds\n\nSKU | Amount\n--- | ---:\nB | 125\n\n## Adjustments\n\n| SKU | Amount |\n:--- | ---:\nC | 25"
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
        values={}
        for sheet in wb.findall('s:sheets/s:sheet',ns):
            name=sheet.attrib['name']
            path=rels[sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
            path=path[1:] if path.startswith('/') else 'xl/'+path
            x=ET.fromstring(z.read(path))
            val=x.find('.//s:c[@r="B2"]',ns)
            assert val is not None and val.get("t","n")=="n"
            values[name]=val.findtext('s:v',namespaces=ns)
        print('MESSAGE_XLSX',values,flush=True)
        expect={'Sales':'100','Refunds':'125','Adjustments':'25'}
        assert values==({'Sales':'100'} if sys.argv[1]=='base' else expect),values