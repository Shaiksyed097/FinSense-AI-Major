"""Generate a synthetic PDF statement for integration testing."""

from pathlib import Path

import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


folder = Path("data/evaluation/statements")

df = pd.read_csv(
    folder / "sample_statement.csv",
    dtype=str,
).fillna("")

output = folder / "sample_statement.pdf"

document = SimpleDocTemplate(
    str(output),
    pagesize=A4,
    rightMargin=25,
    leftMargin=25,
    topMargin=30,
    bottomMargin=30,
)

styles = getSampleStyleSheet()

story = [
    Paragraph(
        "FinSense AI - Synthetic Bank Statement",
        styles["Title"],
    ),
    Spacer(1, 12),
    Paragraph(
        "Account: TEST-ACCOUNT-001",
        styles["Normal"],
    ),
    Paragraph(
        "Statement period: November 2026",
        styles["Normal"],
    ),
    Paragraph(
        "Synthetic data for software testing only.",
        styles["Normal"],
    ),
    Spacer(1, 15),
]

table_data = [
    df.columns.tolist(),
    *df.values.tolist(),
]

table = Table(
    table_data,
    colWidths=[90, 265, 80, 80],
    repeatRows=1,
)

table.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#17324D")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 8),
    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ("TOPPADDING", (0, 0), (-1, -1), 8),
    ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
]))

story.append(table)

document.build(story)

print("PDF generated:", output)
print("PDF size:", output.stat().st_size, "bytes")
print("Source rows:", len(df))

print("\nPDF GENERATION COMPLETED")
