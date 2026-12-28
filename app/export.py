from io import BytesIO
from decimal import Decimal
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
import os

def build_ranking_pdf(rows, title):
    out=BytesIO()
    doc=SimpleDocTemplate(out,pagesize=landscape(A4),rightMargin=28,leftMargin=28,topMargin=28,bottomMargin=28)
    styles=getSampleStyleSheet()
    story=[Paragraph(title,styles['Title']),Spacer(1,14)]
    data=[['№','Ism-familiya','Ball','Daraja']]
    for i,row in enumerate(rows,1):
        result=row['result']
        final=Decimal(result['final']).quantize(Decimal('0.01'))
        data.append([str(i),row['full_name'],str(final),'—'])
    table=Table(data,colWidths=[42,360,90,110],repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#193b63')),
        ('TEXTCOLOR',(0,0),(-1,0),colors.white),
        ('FONTNAME',(0,0),(-1,-1),'Helvetica'),
        ('FONTSIZE',(0,0),(-1,-1),10),
        ('GRID',(0,0),(-1,-1),0.4,colors.HexColor('#9aa7b5')),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef3f8')]),
        ('ALIGN',(0,0),(0,-1),'CENTER'),
        ('ALIGN',(2,1),(-1,-1),'CENTER'),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),
        ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)
    ]))
    story.append(table)
    doc.build(story)
    out.seek(0)
    return out
