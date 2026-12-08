from pathlib import Path
import re
import sys

from docx import Document
from PIL import Image, ImageDraw
from pypdf import PdfReader


WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
NAME = "Курсовая_Галкин_NORTHSIDE"
build_path = ROOT / "output" / "coursework-final" / NAME
doc = Document(build_path.with_suffix(".docx"))
pdf = PdfReader(build_path.with_suffix(".pdf"))
page_texts = [page.extract_text().strip() for page in pdf.pages]
headings = [p.text for p in doc.paragraphs if p.style.name in {"Heading 1", "Heading 2"}]
for i, text in enumerate(page_texts, 1):
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines() if line.strip()]
    print(f"{i:02} {len(text.split()):3}", " | ".join(lines[:3]), " ... ", " | ".join(lines[-2:]))
print("\nTOC:\n" + page_texts[3])
print("\nHeadings:", len(headings), "| Figures:", len(doc.inline_shapes), "| Tables:", len(doc.tables))
assert all(len(page.mediabox) == 4 for page in pdf.pages)
assert all(len(text.split()) > 10 for text in page_texts)
assert "СОДЕРЖАНИЕ" in page_texts[3]
assert "контрольные примеры" in page_texts[3].lower()
assert "8 106,50 BYN" in " ".join(page_texts)

render_dir = WORK / (sys.argv[1] if len(sys.argv) > 1 else "pages")
page_files = sorted(render_dir.glob("page-*.png"), key=lambda f: int(f.stem.split("-")[-1]))
assert len(page_files) == len(page_texts), (len(page_files), len(page_texts))
for offset in range(0, len(page_files), 4):
    canvas = Image.new("RGB", (872, 1272), "#e8e8e8")
    draw = ImageDraw.Draw(canvas)
    for pos, filename in enumerate(page_files[offset:offset+4]):
        with Image.open(filename) as page:
            page.thumbnail((408, 592))
            x, y = 12 + (pos % 2) * 436, 24 + (pos // 2) * 630
            canvas.paste(page, (x, y))
            draw.text((x, y - 16), f"Page {offset + pos + 1}", fill="black")
    canvas.save(render_dir / f"sheet-{offset//4+1}.png")
