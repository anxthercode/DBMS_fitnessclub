from pathlib import Path
import json, importlib.util, tempfile
from pypdf import PdfReader
root=Path(__file__).resolve().parent
pdf=root/'section2-review.pdf'
out=root/'render-final';out.mkdir(exist_ok=True)
tempfile.tempdir=str(root)
renderer_path=Path('C:/Users/Asus/.codex/plugins/cache/openai-primary-runtime/documents/26.1030.10813/skills/documents/render_docx.py')
spec=importlib.util.spec_from_file_location('section_renderer',renderer_path)
renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
# Word supplies the PDF backend because this Windows runtime has no LibreOffice.
# The skill's canonical rasterizer still produces the page PNGs using bundled Poppler.
renderer.convert_to_pdf=lambda *args,**kwargs:(str(pdf),{})
renderer.rasterize(str(root.parents[1]/'output/coursework-section-2/Раздел_2_АИС_фитнес-клуба.docx'),str(out),144,verbose=False,emit_pdf=False)
inventory=[]
for i,p in enumerate(PdfReader(pdf).pages):
 text=p.extract_text()
 inventory.append({'page':i+1,'size':[float(p.mediabox.width),float(p.mediabox.height)],'characters':len(text),'start':text[:105].replace('\n',' '),'end':text[-130:].replace('\n',' ')})
(root/'page-inventory.json').write_text(json.dumps(inventory,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(inventory,ensure_ascii=False,indent=2))
