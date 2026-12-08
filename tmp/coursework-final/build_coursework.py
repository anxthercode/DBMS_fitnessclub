from pathlib import Path
import re
from textwrap import dedent

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image


WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
SOURCE = Path("D:/Bsuir/3 курс/курсовая СУБД/Курсовая СУБД Галкин по СТП.docx")
OUTPUT = ROOT / "output" / "coursework-final" / "Курсовая_Галкин_NORTHSIDE.docx"
INVENTORY = WORK / "inventory"
FIGURES = {
    "chen": (INVENTORY / "0-181-0.png", 16.3, 10.8),
    "client": (INVENTORY / "0-208-0.png", 16.0, 10.0),
    "trainer": (INVENTORY / "0-215-0.png", 15.9, 8.7),
    "admin": (INVENTORY / "0-224-0.png", 16.0, 12.5),
    "algorithm": (INVENTORY / "0-231-0.png", 16.0, 14.0),
    "order": (INVENTORY / "0-320-0.png", 15.6, 8.5),
    "verification": (next((ROOT / "frontend/test-results/http").glob("*/verification-required.png")), 12.1, 7.5),
    "confirmed": (INVENTORY / "0-332-0.png", 14.8, 7.0),
    "exchange": (ROOT / "frontend/.local/desktop-review-2026-10-30/admin-exchange.png", 14.3, 7.2),
    "report": (INVENTORY / "northside-sales-evidence.png", 15.5, 12.0),
}
CROPS = {
    "verification": (392, 107, 1047, 600),
    "exchange": (300, 228, 1150, 724),
}
TABLES = {
    "1.1": (0.18, 0.39, 0.43),
    "2.1": (0.24, 0.12, 0.64),
    "3.1": (0.29, 0.32, 0.39),
    "4.1": (0.32, 0.31, 0.37),
}
REFERENCES = [
    ("Mindbody. Business App [Электронный ресурс]. – URL", "https://www.mindbodyonline.com/business/business-app"),
    ("ABC Glofox. Gym Management Software [Электронный ресурс]. – URL", "https://www.glofox.com/business-types/gym-management-software/"),
    ("1С:Фитнес клуб. Расписание и онлайн-запись [Электронный ресурс]. – URL", "https://www.fitness1c.ru/schedule_record"),
    ("Chen, P. P.-S. The Entity-Relationship Model – Toward a Unified View of Data / P. P.-S. Chen // ACM Transactions on Database Systems. – 1976. – Vol. 1, № 1. – P. 9–36.", None),
    ("asyncpg. Usage [Электронный ресурс]. – URL", "https://magicstack.github.io/asyncpg/current/usage.html"),
    ("PostgreSQL 18 Documentation. Constraints [Электронный ресурс]. – URL", "https://www.postgresql.org/docs/18/ddl-constraints.html"),
    ("PostgreSQL 18 Documentation. Range Types [Электронный ресурс]. – URL", "https://www.postgresql.org/docs/18/rangetypes.html"),
    ("PostgreSQL 18 Documentation. Partial Indexes [Электронный ресурс]. – URL", "https://www.postgresql.org/docs/18/indexes-partial.html"),
    ("PostgreSQL 18 Documentation. Transactions [Электронный ресурс]. – URL", "https://www.postgresql.org/docs/18/tutorial-transactions.html"),
]
CONCLUSION = [
    "В курсовом проекте разработана АИС управления фитнес-клубом NORTHSIDE. Клиент может подобрать услугу, оформить покупку и записаться к тренеру. Тренер ведёт расписание и отмечает результаты занятий. Администратор управляет тарифами, регистрирует использование пропусков и получает сводки по работе клуба.",
    "В PostgreSQL реализована схема из 30 прикладных таблиц. Модель связывает продажу с выданным правом и сохраняет условия покупки. Частичные индексы закрепляют слот и оплаченное занятие за одной заявкой. Ограничение исключения предотвращает пересечения в расписании тренера. Транзакционная обработка связывает успешный платёж со статусом заказа и выдачей услуг.",
    "Контрольные примеры подтвердили, что после повторного запроса оплаты услуги выдаются однократно, а при одновременной записи на одно время сохраняется один резерв. На демонстрационных данных за семь дней сформирован отчёт о продажах на 8 106,50 BYN и получена выгрузка из 12 тарифов. Эти результаты показывают, как сведения о заказах, заявках и посещениях используются в ежедневной работе клуба и в итоговой отчётности.",
]


def amend_line(paragraph, new_text):
    # Keep the original text run and its typography on preserved front pages.
    runs = [r for r in paragraph.runs if r.text]
    assert runs, paragraph.text
    runs[0].text = new_text
    for r in runs[1:]:
        r.text = ""


def preserve_front_matter(doc):
    cover = doc.paragraphs[3]
    amend_line(cover, cover.text.replace("БелорусскиЙ", "Белорусский"))
    assignment = doc.tables[1]
    replacements = {
        14: ("Задачи, решаемые", "Задачи, решаемые в проекте: регистрация и "),
        15: ("авторизация пользователей", "вход пользователей с разграничением прав, ведение тарифов и расписания, "),
        16: ("приложениями и окружениями", "оформление заказов и имитация оплаты услуг, приём заявок на "),
        17: ("продвижение и откат", "персональные тренировки и первые визиты, учёт посещений, "),
        18: ("установок", "обмен тарифами и формирование отчётов."),
        36: ("структуры название темы", "структуры АИС. Проектирование базы данных и приложения. "),
        37: ("Постановка задачи", "Постановка задачи – 01.10.26"),
    }
    for row_index, (fragment, new_text) in replacements.items():
        paragraphs = [
            p for cell in assignment.rows[row_index].cells for p in cell.paragraphs
            if fragment in p.text
        ]
        if not paragraphs and row_index == 37:
            paragraphs = [
                p for row in assignment.rows for cell in row.cells for p in cell.paragraphs
                if "приложения Постановка задачи" in p.text
            ]
        assert paragraphs, (row_index, fragment)
        amend_line(paragraphs[0], new_text)

    body = doc._element.body
    toc = next(child for child in body if child.tag == qn("w:sdt"))
    for node in toc.iter(qn("w:instrText")):
        if "TOC" in node.text:
            node.text = node.text.replace("1-3", "1-2")
    intro = next(p._p for p in doc.paragraphs if p.text == "ВВЕДЕНИЕ")
    for child in list(body)[body.index(intro):-1]:
        body.remove(child)


def set_fonts(style, font="Times New Roman", size=14):
    style.font.name = font
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for key in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
        fonts.attrib.pop(qn("w:" + key), None)
    for key in ("ascii", "hAnsi", "cs", "eastAsia"):
        fonts.set(qn("w:" + key), font)


def configure_body(doc):
    body = doc.styles["Курсач"]
    set_fonts(body)
    fmt = body.paragraph_format
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    fmt.first_line_indent = Cm(1.25)
    fmt.line_spacing = 1.10
    fmt.space_before, fmt.space_after = Pt(0), Pt(4)
    fmt.widow_control = True
    for level in (1, 2):
        style = doc.styles[f"Heading {level}"]
        set_fonts(style)
        style.font.bold = True
        fmt = style.paragraph_format
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fmt.left_indent, fmt.first_line_indent = Cm(0), Cm(1.25)
        fmt.line_spacing = 1.10
        fmt.space_before = Pt(0 if level == 1 else 12)
        fmt.space_after = Pt(10 if level == 1 else 6)
        fmt.keep_with_next = True
        fmt.keep_together = True


def prose(doc, text):
    p = doc.add_paragraph(style="Курсач")
    previous = p._p.getprevious()
    if previous is not None and previous.tag == qn("w:tbl"):
        p.paragraph_format.space_before = Pt(5)
    for idx, part in enumerate(text.split("`")):
        run = p.add_run(part)
        if idx % 2:
            run.font.name = "Consolas"
            run.font.size = Pt(11)
    return p


def heading(doc, title, level):
    p = doc.add_paragraph(title, style=f"Heading {level}")
    if level == 1 and title != "ВВЕДЕНИЕ":
        p.paragraph_format.page_break_before = True
    if level == 1 and not title[0].isdigit():
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
    return p


def caption(doc, text, *, figure=False):
    p = doc.add_paragraph(style="Курсач")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if figure else WD_ALIGN_PARAGRAPH.LEFT
    fmt = p.paragraph_format
    fmt.first_line_indent = Cm(0)
    fmt.space_before = Pt(2 if figure else 6)
    fmt.space_after = Pt(9 if figure else 4)
    fmt.keep_with_next = not figure
    fmt.keep_together = True
    p.add_run(text).font.size = Pt(12)
    return p


def add_figure(doc, spec):
    key, label = spec.split("|", 1)
    path, max_width, max_height = FIGURES[key]
    with Image.open(path) as im:
        width, height = im.size
    p = doc.add_paragraph(style="Курсач")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fmt = p.paragraph_format
    fmt.first_line_indent = Cm(0)
    fmt.keep_with_next = True
    fmt.space_before, fmt.space_after = Pt(4), Pt(0)
    left, top, right, bottom = CROPS.get(key, (0, 0, width, height))
    aspect = (right - left) / (bottom - top)
    figure_width = min(max_width, max_height * aspect)
    figure = p.add_run().add_picture(str(path), width=Cm(figure_width), height=Cm(figure_width / aspect))
    if key in CROPS:
        rect = OxmlElement("a:srcRect")
        for side, fraction in {"l": left / width, "t": top / height,
                               "r": (width - right) / width, "b": (height - bottom) / height}.items():
            rect.set(side, str(round(fraction * 100000)))
        figure._inline.graphic.graphicData.pic.blipFill.insert(1, rect)
    figure._inline.docPr.set("descr", label)
    caption(doc, label, figure=True)


def add_table(doc, title, values):
    key = title.split()[1]
    shares = TABLES[key]
    caption(doc, title)
    table = doc.add_table(rows=len(values), cols=len(shares))
    table.style = "Table Grid"
    table.autofit = False
    for col, fraction in zip(table.columns, shares, strict=True):
        col.width = Cm(fraction * 16.5)
        for cell in col.cells:
            cell.width = col.width
    for i, (row, entries) in enumerate(zip(table.rows, values, strict=True)):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement("w:cantSplit"))
        if i == 0:
            trpr.append(OxmlElement("w:tblHeader"))
        for j, (cell, entry) in enumerate(zip(row.cells, entries, strict=True)):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.style = "Курсач"
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            fmt = p.paragraph_format
            fmt.first_line_indent = Cm(0)
            fmt.line_spacing = 1.0
            fmt.space_before, fmt.space_after = Pt(3), Pt(3)
            fmt.keep_with_next = i < len(values) - 1
            if key == "2.1" and j == 1:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(entry)
            run.bold = i == 0
            run.font.size = Pt(12)
            if i == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "F1F1F1")
                cell._tc.get_or_add_tcPr().append(shade)


def append_markdown(doc, text):
    lines = iter(text.splitlines())
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("## "):
            heading(doc, line[3:], 2)
        elif line.startswith("# "):
            heading(doc, line[2:], 1)
        elif line.startswith(":::figure "):
            add_figure(doc, line[10:])
        elif line.startswith(":::table "):
            values = []
            for content in lines:
                if content == ":::":
                    break
                values.append([entry.strip() for entry in content.split("|")])
            add_table(doc, line[9:], values)
        else:
            prose(doc, line)


def add_references(doc):
    heading(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", 1)
    for i, (name, url) in enumerate(REFERENCES, 1):
        p = prose(doc, f"{i}. {name}")
        fmt = p.paragraph_format
        fmt.left_indent, fmt.first_line_indent = Cm(0.65), Cm(-0.65)
        fmt.keep_together = True
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if url:
            p.add_run(f": {url} (дата обращения 08.12.2026).")


def code_block(doc, title, source, code, *, new_page=False):
    p = caption(doc, title)
    p.paragraph_format.page_break_before = new_page
    p.runs[0].bold = True
    p = caption(doc, source)
    p.runs[0].italic = True
    for line in code.splitlines():
        p = doc.add_paragraph(style="Курсач")
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fmt = p.paragraph_format
        fmt.first_line_indent = Cm(0)
        fmt.space_before, fmt.space_after = Pt(0), Pt(0)
        fmt.line_spacing = Pt(13)
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(10.5)


def read_source(relative_path):
    return (ROOT / relative_path).read_text(encoding="utf-8")


def add_appendix(doc):
    heading(doc, "ПРИЛОЖЕНИЕ А", 1)
    p = caption(doc, "(обязательное)", figure=True)
    p.paragraph_format.keep_with_next = True
    p = caption(doc, "Листинг основных функций программного модуля", figure=True)
    p.runs[0].bold = True
    p.paragraph_format.keep_with_next = True

    schema_file = "backend/migrations/versions/0005_personal_training.py"
    schema = read_source(schema_file)
    exclusion = dedent(re.search(r"^ +EXCLUDE USING gist \(.*?WHERE \(status<>'cancelled'\)", schema, re.M | re.S)[0])
    index = dedent(re.search(r"^ +CREATE UNIQUE INDEX booking_slot_reserved.*?;", schema, re.M | re.S)[0])
    code_block(doc, "А.1 Ограничения интервала и резерва", schema_file, exclusion + "\n\n" + index)

    booking_file = "backend/app/bookings/service.py"
    booking = read_source(booking_file)
    cancel = re.search(r"^def client_cancellation_allowed.*?(?=\n\n\n)", booking, re.M | re.S)[0]
    book = re.search(r"^async def book\(.*?(?=\n\n\n)", booking, re.M | re.S)[0]
    book = book.replace(
        'INSERT INTO bookings(membership_id,training_credit_id,training_slot_id)',
        'INSERT INTO bookings("\n        "membership_id,training_credit_id,training_slot_id)',
    ).replace(
        'await repo.notify(conn, user["id"], slot["trainer_id"], booking_id, "pending")',
        'await repo.notify(\n        conn, user["id"], slot["trainer_id"], booking_id, "pending"\n    )',
    )
    code_block(doc, "А.2 Создание заявки и граница отмены", booking_file, cancel + "\n\n" + book)

    payment_file = "backend/app/payments/service.py"
    payment = read_source(payment_file)
    payment = payment[payment.index("async def pay("):].strip()
    payment = payment.replace(
        'await audit(connection, user_id, "payment_failed" if reason else "payment_succeeded", order_id)',
        'await audit(\n        connection, user_id,\n        "payment_failed" if reason else "payment_succeeded", order_id\n    )',
    )
    code_block(doc, "А.3 Обработка имитации оплаты", payment_file, payment, new_page=True)

    reports_file = "backend/app/reports/repository.py"
    reports = read_source(reports_file)
    query = dedent(re.search(r"^ +SELECT \(p\.created_at.*?GROUP BY 1 ORDER BY 1", reports, re.M | re.S)[0])
    code_block(doc, "А.4 Расчёт продаж по датам оплаты", reports_file, query)


def build():
    doc = Document(SOURCE)
    preserve_front_matter(doc)
    configure_body(doc)
    for file in ("body.md", "chapter4.md"):
        append_markdown(doc, (WORK / file).read_text(encoding="utf-8"))
    heading(doc, "ЗАКЛЮЧЕНИЕ", 1)
    for text in CONCLUSION:
        prose(doc, text)
    add_references(doc)
    add_appendix(doc)
    doc.core_properties.title = "АИС управления фитнес-клубом"
    doc.core_properties.subject = "Пояснительная записка к курсовому проекту по дисциплине «Системы управления базами данных»"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    build()
