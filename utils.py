import sqlite3
from datetime import datetime
import os
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

def generate_pdf_report():
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    rows = c.execute(
        "SELECT id, timestamp, filename, result_count FROM requests ORDER BY id ASC"
    ).fetchall()
    conn.close()

    if not rows:
        rows = []

    pdf_path = 'static/report.pdf'
    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    font_name = 'Helvetica'
    font_path = 'static/fonts/DejaVuSans.ttf'
    
    if os.path.exists(font_path):
        try:
            pdfmetrics.registerFont(TTFont('DejaVuSans', font_path))
            font_name = 'DejaVuSans'
        except Exception as e:
            print(f"Ошибка загрузки шрифта: {e}")
    else:
        print(f"Шрифт не найден по пути: {font_path}")

    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontName=font_name,
        fontSize=16,
        alignment=1,
        spaceAfter=12
    )
    elements.append(Paragraph("Отчёт по детекции пешеходов", title_style))
    elements.append(Spacer(1, 0.2 * inch))

    text_style = ParagraphStyle(
        'CustomText',
        parent=styles['Normal'],
        fontName=font_name,
        fontSize=12,
        alignment=0
    )
    elements.append(Paragraph(f"Сгенерирован: {datetime.now().strftime('%Y-%m-%d %H:%M')}", text_style))
    elements.append(Paragraph("Проект: MsLuSan", text_style))
    elements.append(Spacer(1, 0.3 * inch))

    data = [["ID", "Дата/время", "Имя файла", "Кол-во"]]
    for row in rows:
        if len(row) >= 4:
            timestamp = row[1][:19] if row[1] else "Нет данных"
            filename = str(row[2]) if row[2] else "Нет данных"
            count = str(row[3]) if row[3] is not None else "0"
            data.append([str(row[0]), timestamp, filename, count])

    table = Table(data, colWidths=[0.7*inch, 1.8*inch, 2.5*inch, 1.0*inch])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), font_name),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('FONTNAME', (0, 1), (-1, -1), font_name),
        ('FONTSIZE', (0, 1), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 4),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
    ]))

    elements.append(table)

    if len(rows) > 0:
        total = sum(row[3] for row in rows if len(row) >= 4 and row[3] is not None)
        elements.append(Spacer(1, 0.2 * inch))
        elements.append(Paragraph(f"Всего обработок: {len(rows)}", text_style))
        elements.append(Paragraph(f"Обнаружено пешеходов: {total}", text_style))

    doc.build(elements)
    return pdf_path