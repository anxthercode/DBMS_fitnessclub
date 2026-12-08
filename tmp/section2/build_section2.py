from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO
import re, json, hashlib
from lxml import etree
from PIL import Image
from docx import Document
from docx.shared import Mm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[2]
TASK=ROOT/'tmp/section2'
OUT=ROOT/'output/coursework-section-2'
OUT.mkdir(exist_ok=True,parents=True)
FINAL=OUT/'Раздел_2_АИС_фитнес-клуба.docx'
TEXT=TASK.joinpath('section2.md').read_text(encoding='utf-8')
SOURCE=Path('D:/Bsuir/3 курс/курсовая СУБД')
FIGURES={
 'chen':SOURCE/'fitness_club_chen.png',
 'er':SOURCE/'er-diagram.png',
 'usecase_client':SOURCE/'use-case-client.png',
 'usecase_trainer':SOURCE/'use-case-trainer.png',
 'usecase_administrator':SOURCE/'use-case-administrator.png',
 'algorithm':SOURCE/'fitness_club_algorithm.png',
}
footnotes={int(n):t for n,t in re.findall(r'^\[\^(\d+)\]: (.+)$',TEXT,re.M)}
TEXT=re.sub(r'^\[\^\d+\]: .+\n?', '', TEXT, flags=re.M)
assert not re.search(r'\b(?:был|были|была|было)\b',TEXT,re.I)
doc=Document()

def font(style,size=14,bold=False):
 style.font.name='Times New Roman';style.font.size=Pt(size);style.font.bold=bold;style.font.color.rgb=RGBColor(0,0,0)
 rf=style.element.get_or_add_rPr().get_or_add_rFonts()
 for k in list(rf.attrib):
  if k.endswith('Theme'):del rf.attrib[k]
 for k in ('ascii','hAnsi','eastAsia','cs'):rf.set(qn('w:'+k),'Times New Roman')
 for ppr in style.element.findall(qn('w:pPr')):
  for border in ppr.findall(qn('w:pBdr')):ppr.remove(border)

normal=doc.styles['Normal'];font(normal)
pf=normal.paragraph_format
pf.line_spacing=1.15;pf.space_before=Pt(0);pf.space_after=Pt(0)
pf.first_line_indent=Mm(12.5);pf.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY;pf.widow_control=True
for name in ['Title','Heading 1','Heading 2']:
 s=doc.styles[name];font(s,14,True);p=s.paragraph_format
 p.line_spacing=1.15;p.space_before=Pt(0);p.space_after=Pt(14);p.first_line_indent=Mm(12.5)
 p.keep_with_next=True;p.keep_together=True;p.alignment=WD_ALIGN_PARAGRAPH.LEFT
doc.styles['Heading 2'].paragraph_format.space_before=Pt(14)
for name in ('Caption','Footnote Text','Footnote Reference'):
 if name not in doc.styles:
  from docx.enum.style import WD_STYLE_TYPE
  doc.styles.add_style(name,WD_STYLE_TYPE.CHARACTER if name=='Footnote Reference' else WD_STYLE_TYPE.PARAGRAPH)
font(doc.styles['Caption'],14)
cp=doc.styles['Caption'].paragraph_format;cp.alignment=WD_ALIGN_PARAGRAPH.CENTER
cp.first_line_indent=Mm(0);cp.line_spacing=1;cp.space_before=Pt(8);cp.space_after=Pt(0)
cp.keep_together=True
font(doc.styles['Footnote Text'],10)
fp=doc.styles['Footnote Text'].paragraph_format;fp.line_spacing=1;fp.first_line_indent=Mm(0);fp.alignment=WD_ALIGN_PARAGRAPH.LEFT
font(doc.styles['Footnote Reference'],10)
doc.styles['Footnote Reference'].font.superscript=True

def page(s,kind='a4'):
 sizes={'a4':(210,297),'a3':(420,297),'a3portrait':(297,420)}
 w,h=sizes[kind];s.page_width=Mm(w);s.page_height=Mm(h)
 s.top_margin=Mm(20);s.bottom_margin=Mm(20);s.left_margin=Mm(30);s.right_margin=Mm(15)
 s.header_distance=Mm(10);s.footer_distance=Mm(10)
 s.start_type=WD_SECTION_START.NEW_PAGE
 for footer in [s.footer]:
  p=footer.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1
  if not p.text and not p._p.xpath('.//w:fldChar'):
   r=p.add_run();r.font.size=Pt(12)
   a=OxmlElement('w:fldChar');a.set(qn('w:fldCharType'),'begin')
   b=OxmlElement('w:instrText');b.text=' PAGE '
   c=OxmlElement('w:fldChar');c.set(qn('w:fldCharType'),'end')
   r._r.extend([a,b,c])
page(doc.sections[0])

def add_text(p,text):
 for token in re.split(r'(\[\^\d+\])',text):
  m=re.fullmatch(r'\[\^(\d+)\]',token)
  if m:
   r=p.add_run();r.style=doc.styles['Footnote Reference']
   x=OxmlElement('w:footnoteReference');x.set(qn('w:id'),m.group(1));r._r.append(x)
  else:p.add_run(token)

def paragraph(text):
 p=doc.add_paragraph();add_text(p,text)
 if text.startswith(('Клиент использует систему','Тренер использует систему','Администратор обеспечивает')):
  p.paragraph_format.keep_with_next=True;p.paragraph_format.keep_together=True;p.paragraph_format.space_after=Pt(6)
 if text.startswith('– '):
  p.paragraph_format.left_indent=Mm(12.5);p.paragraph_format.first_line_indent=Mm(-5)
 if re.match(r'^\d+\)',text):
  p.paragraph_format.left_indent=Mm(12.5);p.paragraph_format.first_line_indent=Mm(-5)
 return p

table_count=0
def table(lines):
 global table_count
 table_count+=1
 data=[[s.strip() for s in row.strip().strip('|').split('|')] for row in lines if not re.match(r'^\|\s*-',row)]
 t=doc.add_table(rows=0,cols=len(data[0]));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 grids={1:[40,72,53],2:[39,48,78],3:[75,90],4:[35,130],5:[29,88,48]}
 widths=grids[table_count]
 for c,w in zip(t.columns,widths):c.width=Mm(w)
 pr=t._tbl.tblPr
 b=OxmlElement('w:tblBorders')
 for edge in ['top','left','bottom','right','insideH','insideV']:
  el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'6');el.set(qn('w:color'),'D9D9D9');b.append(el)
 pr.append(b)
 for idx,values in enumerate(data):
  row=t.add_row();trpr=row._tr.get_or_add_trPr();trpr.append(OxmlElement('w:cantSplit'))
  if idx==0:trpr.append(OxmlElement('w:tblHeader'))
  for j,(cell,value) in enumerate(zip(row.cells,values)):
   cell.width=Mm(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   tcpr=cell._tc.get_or_add_tcPr();mar=OxmlElement('w:tcMar')
   for k,n in [('top',70),('bottom',70),('left',90),('right',90)]:
    el=OxmlElement('w:'+k);el.set(qn('w:w'),str(n));el.set(qn('w:type'),'dxa');mar.append(el)
   tcpr.append(mar)
   if idx==0:
    sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'EDEDED');tcpr.append(sh)
   p=cell.paragraphs[0];p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1
   if idx==0:p.paragraph_format.keep_with_next=True
   p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
   p.alignment=WD_ALIGN_PARAGRAPH.CENTER if idx==0 else WD_ALIGN_PARAGRAPH.LEFT
   # Semicolons separate identifiers without creating narrow, long lines.
   if table_count==1 and j==1:value=value.replace('; ',';\n')
   r=p.add_run(value);r.font.size=Pt(12);r.bold=idx==0
 p=doc.add_paragraph();p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(0)
 p.add_run().font.size=Pt(4)

manifest=[]
def figure(key,caption):
 src=FIGURES[key]
 kind='a3' if key in ('chen','er') else 'a4'
 if kind=='a3':
  s=doc.add_section(WD_SECTION_START.NEW_PAGE);page(s,kind)
  # Compact the paragraph that carries the section break.
  prev=doc.paragraphs[-1];prev.paragraph_format.first_line_indent=Mm(0);prev.paragraph_format.line_spacing=1;prev.paragraph_format.space_after=Pt(0)
  for r in prev.runs:r.font.size=Pt(1)
 else:s=doc.sections[-1]
 with Image.open(src) as im:w,h=im.size
 maxw=(s.page_width-s.left_margin-s.right_margin)/36000
 maxh=(s.page_height-s.top_margin-s.bottom_margin)/36000-18
 if key=='usecase_administrator':maxh=min(maxh,176)
 scale=min(maxw/w,maxh/h)
 p=doc.add_paragraph();p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1
 p.paragraph_format.keep_with_next=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.add_run().add_picture(str(src),width=Mm(w*scale),height=Mm(h*scale))
 p._p.xpath('.//wp:docPr')[0].set('descr',caption)
 doc.add_paragraph(caption,'Caption')
 manifest.append({'key':key,'path':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'size':[w,h],'width_mm':round(w*scale,1),'height_mm':round(h*scale,1)})
 if kind=='a3':
  s=doc.add_section(WD_SECTION_START.NEW_PAGE);page(s)

# Put the architecture and module description before the role diagrams.
# This keeps the chapter's opening substantial and pairs each role with its drawing.
start=TEXT.index('Клиентская часть создается')
end=TEXT.index('Проектирование покупки строится')
architecture=TEXT[start:end]
TEXT=TEXT[:start]+TEXT[end:]
pos=TEXT.index('Функциональные возможности приложения определяются')
TEXT=TEXT[:pos]+architecture+TEXT[pos:]
lines=TEXT.strip().splitlines();i=0
while i<len(lines):
 line=lines[i].strip()
 if not line:i+=1;continue
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].strip().startswith('|'):rows.append(lines[i]);i+=1
  table(rows);continue
 if line.startswith('# '):
  p=doc.add_paragraph(line[2:],'Title')
  # Keep a heading level for the chapter in Word navigation.
  pp=p._p.get_or_add_pPr();x=OxmlElement('w:outlineLvl');x.set(qn('w:val'),'0');pp.append(x)
 elif line.startswith('## '):
  p=doc.add_paragraph(line[3:],'Heading 2')
  if line.startswith('## 2.2'):p.paragraph_format.page_break_before=True
 elif line.startswith('[[FIGURE:'):
  m=re.fullmatch(r'\[\[FIGURE:(\w+)\|(.+)\]\]',line);figure(*m.groups())
 elif line.startswith('Таблица '):
  p=paragraph(line);p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1.15
  p.paragraph_format.keep_with_next=True;p.paragraph_format.space_before=Pt(12);p.paragraph_format.space_after=Pt(6)
  p.alignment=WD_ALIGN_PARAGRAPH.LEFT
 else:paragraph(line)
 i+=1

doc.core_properties.title='Проектирование структуры АИС управления фитнес-клубом'
doc.core_properties.subject='Раздел 2 пояснительной записки'
doc.core_properties.author='';doc.core_properties.last_modified_by='';doc.core_properties.comments=''
lang=OxmlElement('w:lang');lang.set(qn('w:val'),'ru-RU');normal.element.get_or_add_rPr().append(lang)
doc.settings.element.append(OxmlElement('w:updateFields'))
doc.settings.element[-1].set(qn('w:val'),'true')
doc.save(FINAL)

# Attach native Word footnotes with verified primary-source references.
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
FN=etree.Element('{'+W+'}footnotes',nsmap={'w':W})
for ident,typ in [(-1,'separator'),(0,'continuationSeparator')]:
 f=etree.SubElement(FN,'{'+W+'}footnote',{'{'+W+'}type':typ,'{'+W+'}id':str(ident)})
 p=etree.SubElement(f,'{'+W+'}p');r=etree.SubElement(p,'{'+W+'}r');etree.SubElement(r,'{'+W+'}'+typ)
for ident,text in footnotes.items():
 f=etree.SubElement(FN,'{'+W+'}footnote',{'{'+W+'}id':str(ident)})
 p=etree.SubElement(f,'{'+W+'}p');pr=etree.SubElement(p,'{'+W+'}pPr');etree.SubElement(pr,'{'+W+'}pStyle',{'{'+W+'}val':'FootnoteText'})
 r=etree.SubElement(p,'{'+W+'}r');rp=etree.SubElement(r,'{'+W+'}rPr');etree.SubElement(rp,'{'+W+'}vertAlign',{'{'+W+'}val':'superscript'});etree.SubElement(r,'{'+W+'}footnoteRef')
 r=etree.SubElement(p,'{'+W+'}r');t=etree.SubElement(r,'{'+W+'}t');t.set('{http://www.w3.org/XML/1998/namespace}space','preserve');t.text=' '+text
with ZipFile(FINAL) as z:parts={n:z.read(n) for n in z.namelist()}
parts['word/footnotes.xml']=etree.tostring(FN,xml_declaration=True,encoding='UTF-8',standalone=True)
rels=etree.fromstring(parts['word/_rels/document.xml.rels']);R='http://schemas.openxmlformats.org/package/2006/relationships'
etree.SubElement(rels,'{'+R+'}Relationship',Id='rIdFootnotesSection2',Type='http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes',Target='footnotes.xml')
parts['word/_rels/document.xml.rels']=etree.tostring(rels,xml_declaration=True,encoding='UTF-8',standalone=True)
ct=etree.fromstring(parts['[Content_Types].xml']);etree.SubElement(ct,'{http://schemas.openxmlformats.org/package/2006/content-types}Override',PartName='/word/footnotes.xml',ContentType='application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml')
parts['[Content_Types].xml']=etree.tostring(ct,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(FINAL,'w',ZIP_DEFLATED) as z:
 for n,data in parts.items():z.writestr(n,data)

clean=TEXT
for key,src in FIGURES.items():
 clean=re.sub(r'\[\[FIGURE:'+key+r'\|(.+?)\]\]',lambda m:'!['+m.group(1)+']('+str(src).replace('\\','/')+')\n\n'+m.group(1),clean)
clean+='\n\n'+'\n'.join(f'[^{i}]: {t}' for i,t in footnotes.items())+'\n'
(OUT/'Раздел_2_АИС_фитнес-клуба.md').write_text(clean,encoding='utf-8')
check=Document(FINAL)
with ZipFile(FINAL) as z:
 visible='\n'.join(' '.join(etree.fromstring(z.read(n)).xpath('//w:t/text()',namespaces={'w':W})) for n in ('word/document.xml','word/footnotes.xml'))
 assert not re.search(r'\b(?:был|были|была|было)\b',visible,re.I)
 assert '[[FIGURE' not in visible
 assert len(etree.fromstring(z.read('word/document.xml')).xpath('//w:footnoteReference',namespaces={'w':W}))==7
 assert len(check.inline_shapes)==6 and len(check.tables)==5
report={'final':str(FINAL),'words':len(re.findall(r'\b[\w-]+\b',visible)),'characters':len(visible),'tables':len(check.tables),'figures':manifest,'footnotes':len(footnotes),'forbidden_words':0}
(TASK/'build-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='figures'},ensure_ascii=False,indent=2))
print(json.dumps(manifest,ensure_ascii=False,indent=2))
