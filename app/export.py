from io import BytesIO
from decimal import Decimal
import os
import reportlab
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from xml.sax.saxutils import escape


def _register_fonts():
    reportlab_fonts = os.path.join(os.path.dirname(reportlab.__file__), "fonts")
    candidates = [
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
         "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
        (os.path.join(reportlab_fonts, "Vera.ttf"),
         os.path.join(reportlab_fonts, "VeraBd.ttf")),
    ]
    regular, bold = next(
        ((normal, strong) for normal, strong in candidates
         if os.path.isfile(normal) and os.path.isfile(strong)),
        candidates[-1],
    )
    if "Vera" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Vera", regular))
    if "Vera-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("Vera-Bold", bold))


def _pdf_text(value):
    # Bitstream Vera supports the typographic apostrophes used as Uzbek O‘/G‘.
    return str(value).replace("ʻ", "‘").replace("ʼ", "’")


def build_ranking_pdf(rows, title):
    _register_fonts()
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=28,
        leftMargin=28,
        topMargin=28,
        bottomMargin=28,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "UzbekTitle", parent=styles["Title"], fontName="Vera-Bold",
        fontSize=16, leading=20, alignment=1,
    )
    cell_style = ParagraphStyle(
        "UzbekCell", parent=styles["BodyText"], fontName="Vera",
        fontSize=9, leading=12,
    )
    story = [Paragraph(escape(_pdf_text(title)), title_style), Spacer(1, 14)]
    data = [["No.", "Ism-familiya", "Test balli", "Yozma ball", "Yakuniy ball", "Daraja"]]
    for index, row in enumerate(rows, 1):
        result = row["result"]
        final_score = Decimal(str(result["final"])).quantize(Decimal("0.01"))
        name = Paragraph(escape(_pdf_text(row["full_name"])), cell_style)
        data.append([str(index), name, str(Decimal(str(result["test"])).quantize(Decimal("0.01"))), str(Decimal(str(result["written"])).quantize(Decimal("0.01"))), str(final_score), "—"])

    table = Table(data, colWidths=[38, 290, 85, 85, 95, 90], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#193b63")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Vera-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Vera"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#9aa7b5")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
        ("ALIGN", (0, 0), (0, -1), "CENTER"),
        ("ALIGN", (2, 1), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(table)
    document.build(story)
    output.seek(0)
    return output
