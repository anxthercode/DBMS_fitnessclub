from pathlib import Path
import re
from collections import Counter

from docx import Document
from docx.oxml.ns import qn


path = Path("D:/Bsuir/3 курс/курсовая СУБД/Курсовая СУБД Галкин по СТП.docx")
doc = Document(path)
out = Path(__file__).parent
lines = []
for index, p in enumerate(doc.paragraphs):
    images = [e.get(qn("r:embed")) for e in p._p.xpath(".//a:blip")]
    breaks = p._p.xpath(".//w:br[@w:type='page'] | ./w:pPr/w:sectPr | ./w:pPr/w:pageBreakBefore")
    fields = [e.text for e in p._p.xpath(".//w:instrText")]
    body = p.text.strip().replace("\t", " ⇥ ")
    if body or images or breaks or fields:
        flags = f" [images: {images}]" if images else ""
        flags += " [break]" if breaks else ""
        flags += f" [field: {fields}]" if fields else ""
        lines.append(f"[{index:03d}][{p.style.name}]{flags} {body}")
(out / "source.txt").write_text("\n".join(lines), encoding="utf-8")
print("Paragraphs:", len(doc.paragraphs), "Tables:", len(doc.tables), "Sections:", len(doc.sections))
print("Length words:", len(re.findall(r"\b\w+\b", "\n".join(p.text for p in doc.paragraphs))))
print("Styles:", Counter(p.style.name for p in doc.paragraphs))
for sec in doc.sections:
    print("Section", sec.start_type, sec.different_first_page_header_footer,
          [round(getattr(sec, field).mm, 2) for field in
           ("page_width", "page_height", "top_margin", "right_margin", "bottom_margin", "left_margin", "footer_distance")],
          [(p.text, [x.text for x in p._p.xpath(".//w:instrText")]) for p in sec.footer.paragraphs])
for i, table in enumerate(doc.tables):
    print("Table", i, len(table.rows), "rows", table.cell(0,0).text[:100])
print("Word metadata pages:",
      re.search(rb"<Pages>(\d+)</Pages>", doc.part.package.part_related_by(
          "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties").blob).group(1).decode())
