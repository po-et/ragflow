from pathlib import Path
import xml.etree.ElementTree as ET
import os, zipfile
with zipfile.ZipFile(Path(os.environ['RUNNER_TEMP'])/'runbook.docx') as z:
 root=ET.fromstring(z.read('word/document.xml'))
w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
lines=[]
for p in root.iter(w+'p'):
    para=['']
    for el in p.iter():
        if el.tag==w+'br': para.append('')
        if el.tag==w+'t': para[-1]+=el.text or ''
    lines.append(para)
print('DOCX_LINES',lines)
assert ['```yaml','pipeline:', '  mode: literal','', '  label: A & B','```'] in lines
assert ['north-route','south-route'] in lines
assert ['Ordinary prose\ncontinues here.'] in lines
assert len(list(root.iter(w+'br')))==6
print('DOCX_BREAKS 6')
