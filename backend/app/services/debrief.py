from io import BytesIO
from decimal import Decimal
from textwrap import wrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

from app.engines.mentor import COMPONENTS, review


def render(data):
    stream = BytesIO()
    pdf = Canvas(stream, pagesize=A4, invariant=True)
    pdf.setTitle("FinLit Sandbox | Exercise debrief")
    y = 795

    def write(message, size=11):
        nonlocal y
        pdf.setFont("Helvetica-Bold" if size > 11 else "Helvetica", size)
        for line in wrap(message, 90 if size == 11 else 54):
            if y < 48:
                pdf.showPage()
                y = 795
                pdf.setFont("Helvetica-Bold" if size > 11 else "Helvetica", size)
            pdf.drawString(42, y, line)
            y -= size + 5
        y -= 5

    write("FinLit Sandbox | Exercise debrief", 19)
    write(f'{data["date"]} / {data["version"]} / revision {data["revision"]} / virtual INR')
    write("Opening and closing balances", 15)
    maximum = max(Decimal(1), *(Decimal(v) for row in ("opening", "balances")
                                for v in data[row].values()))
    for field in ("cash", "investments", "debt", "worth"):
        for row, label, color in (("opening", "Open", "#405877"), ("balances", "Close", "#086658")):
            value = data[row][field]
            pdf.setFillColor(color)
            pdf.rect(308, y, float(max(0, Decimal(value)) / maximum * 230), 8, fill=1, stroke=0)
            write(f'{field.title()} / {label}   {value}')
    pdf.setFillColor("#15233B")
    write("Bars show positive amounts on a shared scale. Values include negative net worth.")
    write(f'Health {data["score"]}/100 | {data["coverage"]}% coverage | {data["scoring"]}', 14)
    for name, points, weight in zip(COMPONENTS, data["points"], data["weights"]):
        write(f"{name}   " + ("Unscored" if points is None else f"{points} / {weight}"))
    write(f'03 Jul 2026 | Medical expense INR 40,000 | {data["method"]}', 14)
    write(review(data))
    write("Goals are unavailable in this exercise. Practice comparing reserves and debt in the academy. Educational simulation only.")
    pdf.save()
    return stream.getvalue()
