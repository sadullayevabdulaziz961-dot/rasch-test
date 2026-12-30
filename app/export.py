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
    return str(value).replace("ʻ", "‘").replace("ʼ", "’")


def _format_score(value):
    return str(Decimal(str(value)).quantize(Decimal("0.01")))


def _certificate_level(score):
    score = Decimal(str(score))
    if score >= Decimal("70"):
        return "A+"
    if score >= Decimal("65"):
        return "A"
    if score >= Decimal("60"):
        return "B+"
    if score >= Decimal("55"):
        return "B"
    if score >= Decimal("50"):
        return "C+"
    if score >= Decimal("46"):
        return "C"
    return "—"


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
    data = [[
        "No.", "Ism-familiya", "Test balli", "Yozma balli",
        "O‘rta arifmetik", "Daraja",
    ]]
    for index, row in enumerate(rows, 1):
        result = row["result"]
        test_score = Decimal(str(result["test"]))
        written_score = Decimal(str(result["written"]))
        average_score = (test_score + written_score) / Decimal("2")
        name = Paragraph(escape(_pdf_text(row["full_name"])), cell_style)
        data.append([
            str(index),
            name,
            _format_score(test_score),
            _format_score(written_score),
            _format_score(average_score),
            _certificate_level(average_score),
        ])

    table = Table(data, colWidths=[38, 250, 85, 85, 115, 90], repeatRows=1)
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



def build_certificate_pdf(full_name, score, title):
    """Create an individual, clearly labelled unofficial mock-test certificate."""
    _register_fonts()
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=54,
        leftMargin=54,
        topMargin=48,
        bottomMargin=48,
    )
    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "CertificateHeading", parent=styles["Title"], fontName="Vera-Bold",
        fontSize=25, leading=31, alignment=1, textColor=colors.HexColor("#193b63"),
    )
    name_style = ParagraphStyle(
        "CertificateName", parent=styles["Title"], fontName="Vera-Bold",
        fontSize=22, leading=28, alignment=1,
    )
    body = ParagraphStyle(
        "CertificateBody", parent=styles["BodyText"], fontName="Vera",
        fontSize=12, leading=18, alignment=1,
    )
    score_style = ParagraphStyle(
        "CertificateScore", parent=styles["Title"], fontName="Vera-Bold",
        fontSize=28, leading=34, alignment=1, textColor=colors.HexColor("#1769aa"),
    )
    final_score = Decimal(str(score)).quantize(Decimal("0.01"))
    level = _certificate_level(final_score)
    story = [
        Spacer(1, 30),
        Paragraph("BIOLOGIYA — SINOV SERTIFIKATI", heading),
        Spacer(1, 26),
        Paragraph("Ushbu sertifikat quyidagi ishtirokchiga taqdim etiladi:", body),
        Spacer(1, 12),
        Paragraph(escape(_pdf_text(full_name)), name_style),
        Spacer(1, 18),
        Paragraph(escape(_pdf_text(title)), body),
        Spacer(1, 12),
        Paragraph(f"{final_score} / 82.50 ball", score_style),
        Spacer(1, 8),
        Paragraph(f"Daraja: <b>{escape(level)}</b>", body),
        Spacer(1, 28),
        Paragraph(
            "Ushbu hujjat norasmiy sinov natijasini tasdiqlaydi; davlat namunadagi "
            "milliy sertifikat yoki BMBA hujjati hisoblanmaydi.",
            ParagraphStyle("CertificateNote", parent=body, fontSize=9, leading=13),
        ),
    ]
    document.build(story)
    output.seek(0)
    return output
