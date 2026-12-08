from pathlib import Path
from zipfile import ZipFile
from lxml import etree
import json, hashlib, re
from docx import Document

out = Path('tmp/section2')
out.mkdir(parents=True, exist_ok=True)
paths = {
 'ai_draft': Path('D:/Downloads/Раздел_2_Проектирование_АИС_фитнес-клуба.docx'),
 'galkin': Path('D:/Bsuir/3 курс/курсовая СУБД/Курсовая СУБД Галкин.docx'),
 'rogal': Path('C:/Users/Asus/Downloads/Telegram Desktop/Записка_Рогаль_СУБД_актуальная_готовая_самая.docx'),
 'coursework': Path('C:/Users/Asus/Downloads/Telegram Desktop/Курсовая_СУБД.docx'),
 'explanatory': Path('C:/Users/Asus/Downloads/Telegram Desktop/Пояснительная записка.docx'),
}
ns = {'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
inventory = {}
for key,p in paths.items():
 if not p.exists():
  inventory[key]={'path':str(p),'exists':False}
  continue
 with ZipFile(p) as z:
  root=etree.fromstring(z.read('word/document.xml'))
  texts=[''.join(x.itertext()) for x in []]
  paragraphs=[]
  for node in root.xpath('//w:body/w:p | //w:body/w:tbl',namespaces=ns):
   if node.tag.endswith('tbl'):
    paragraphs.extend([' | '.join(' '.join(c.xpath('.//w:t/text()',namespaces=ns)) for c in row.xpath('./w:tc',namespaces=ns)) for row in node.xpath('./w:tr',namespaces=ns)])
   else: paragraphs.append(''.join(node.xpath('.//w:t/text()',namespaces=ns)))
 (out/f'{key}.txt').write_text('\n'.join(f'[{i}] {t}' for i,t in enumerate(paragraphs)),encoding='utf-8')
 doc=Document(p)
 sections=[]
 for s in doc.sections:
  sections.append({k:round(getattr(s,k).mm,2) if getattr(s,k) is not None else None for k in ('page_width','page_height','top_margin','bottom_margin','left_margin','right_margin','header_distance','footer_distance')})
 formats=[]
 for i,q in enumerate(doc.paragraphs):
  if re.search(r'(^2\s|^2\.1|^2\.2|ПРОЕКТИРОВАН|Проектирование|Рисунок 2|Таблица 2)',q.text):
   f=q.paragraph_format
   formats.append({'i':i,'text':q.text[:210],'style':q.style.name,'alignment':str(q.alignment),'first_indent_mm':f.first_line_indent.mm if f.first_line_indent else None,'line_spacing':str(f.line_spacing),'runs':[{'font':r.font.name,'size':r.font.size.pt if r.font.size else None,'bold':r.bold} for r in q.runs[:5]]})
 inventory[key]={'path':str(p),'exists':True,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'paragraphs':len(paragraphs),'sections':sections,'formats':formats}
 print(key,len(paragraphs),'paragraphs',len(doc.tables),'tables')
(out/'inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')

with ZipFile(paths['ai_draft']) as z:
 for n in z.namelist():
  if n.startswith('word/media/') and not n.endswith('/'):
   p=out/'ai_media'/Path(n).name;p.parent.mkdir(exist_ok=True);p.write_bytes(z.read(n))
   from PIL import Image
   with Image.open(p) as im: print(n, im.size)
for key in ('galkin','ai_draft','rogal'):
 doc=Document(paths[key]);print(key,'sections',inventory[key]['sections'])
 for name in ('Normal','Heading 1','Heading 2','Caption'):
  if name not in doc.styles: continue
  s=doc.styles[name];f=s.paragraph_format
  print(name,s.font.name,s.font.size.pt if s.font.size else None,'indent',f.first_line_indent.mm if f.first_line_indent else None,'line',f.line_spacing,'before',f.space_before.pt if f.space_before else None,'after',f.space_after.pt if f.space_after else None)
archive=Path('D:/Downloads/DBMS_fitnessclub-main (4).zip')
if archive.exists():
 with ZipFile(archive) as z:
  names=z.namelist()
  relevant=[n for n in names if n.endswith(('README.md','docs/database/schema-proposal.md','docs/project-specification.md')) or '/migrations/versions/' in n and n.endswith('.py')]
  for n in relevant:
   dst=out/'archive'/Path(n).relative_to(Path(n).parts[0]); dst.parent.mkdir(parents=True,exist_ok=True); dst.write_bytes(z.read(n))
  comparisons=[]
  for n in names:
   rel=Path(n).relative_to(Path(n).parts[0])
   if str(rel)!='.' and Path(rel).is_file() and (str(rel).startswith(('backend','frontend','docs')) or str(rel)=='README.md') and not re.search(r'(^|/)(node_modules|\.venv|\.local)/|\.env$',n):
    comparisons.append((str(rel),hashlib.sha256(z.read(n)).hexdigest()==hashlib.sha256(Path(rel).read_bytes()).hexdigest()))
  (out/'archive_comparison.json').write_text(json.dumps(comparisons,indent=2),encoding='utf-8')
  print('Archive:',archive,'files',len(names),'compared',len(comparisons),'differing',sum(not b for _,b in comparisons))
