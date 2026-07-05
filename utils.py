import sqlite3
from datetime import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

def generate_pdf_report():
    conn = sqlite3.connect('history.db')
    c = conn.cursor()
    rows = c.execute(
        "SELECT id, timestamp, filename, result_count FROM requests ORDER BY id DESC"
    ).fetchall()
    conn.close()

    pdf_path = 'static/report.pdf'
    c = canvas.Canvas(pdf_path, pagesize=A4)
    width, height = A4

    c.setFont("Helvetica-Bold", 16)
    c.drawString(100, height - 50, "Отчёт по детекции пешеходов")
    c.setFont("Helvetica", 12)
    c.drawString(100, height - 70, f"Сгенерирован: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    c.drawString(100, height - 90, "Проект: MsLuSan")

    y = height - 120
    c.setFont("Helvetica-Bold", 10)
    c.drawString(100, y, "ID")
    c.drawString(150, y, "Дата/время")
    c.drawString(300, y, "Имя файла")
    c.drawString(450, y, "Кол-во пешеходов")
    y -= 20

    c.setFont("Helvetica", 10)
    for row in rows:
        if y < 50:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 10)
        c.drawString(100, y, str(row[0]))
        c.drawString(150, y, row[1][:19])
        c.drawString(300, y, row[2][:30])
        c.drawString(450, y, str(row[3]))
        y -= 18

    c.save()
    return pdf_path