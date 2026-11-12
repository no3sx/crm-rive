"""Exports du registre : CSV (tableur) et PDF (impression, contrôle)."""

import csv
import io
from datetime import date
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas.register import RegisterOut, RegisterRow
from app.services.formatting import euros

HEADERS = [
    "N°",
    "Date d'achat",
    "Désignation",
    "Prix d'achat",
    "Paiement",
    "Lieu d'achat",
    "Vendeur",
    "Téléphone",
    "Lot",
    "Justificatifs",
    "Mention",
]


def _mention(row: RegisterRow) -> str:
    if row.cancelled_at is not None:
        note = f" : {row.cancellation_note}" if row.cancellation_note else ""
        return f"Annulée le {row.cancelled_at:%d/%m/%Y}{note}"
    return "Registre incomplet" if row.incomplete else ""


def _cells(row: RegisterRow, money) -> list[str]:
    return [
        str(row.register_number),
        f"{row.purchase_date:%d/%m/%Y}",
        row.description,
        money(row.purchase_price),
        row.purchase_payment_method or "",
        row.purchase_address or "",
        row.seller_name or "",
        row.seller_phone or "",
        row.lot_label or "",
        str(row.proofs_count) if row.proofs_count else "",
        _mention(row),
    ]


def _csv_money(cents: int) -> str:
    whole, rest = divmod(cents, 100)
    return f"{whole},{rest:02d}"


def register_to_csv(register: RegisterOut) -> str:
    """Point-virgule, virgule décimale, marque d'encodage : s'ouvre tel quel dans Excel."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(HEADERS)
    for row in register.rows:
        writer.writerow(_cells(row, _csv_money))
    return "﻿" + buffer.getvalue()


_BASE = ParagraphStyle("cell", fontName="Helvetica", fontSize=7.5, leading=9)
_BOLD = ParagraphStyle("head", parent=_BASE, fontName="Helvetica-Bold")
_TITLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=16, leading=20)
_SUB = ParagraphStyle("sub", fontName="Helvetica", fontSize=9, leading=12, textColor="#555555")
# Largeurs en mm, pour A4 paysage (277 mm utiles).
_WIDTHS = [10, 18, 48, 20, 18, 40, 28, 23, 22, 18, 32]


def register_to_pdf(register: RegisterOut, printed_on: date) -> bytes:
    buffer = io.BytesIO()

    def footer(canvas, document) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawString(10 * mm, 7 * mm, f"Registre édité le {printed_on:%d/%m/%Y}")
        canvas.drawRightString(287 * mm, 7 * mm, f"Page {document.page}")
        canvas.restoreState()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=10 * mm,
        rightMargin=10 * mm,
        topMargin=10 * mm,
        bottomMargin=13 * mm,
        title="Registre des objets achetés",
    )
    identity = " · ".join(
        part
        for part in (
            register.business_name,
            register.business_siret and f"SIRET {register.business_siret}",
        )
        if part
    )
    story = [Paragraph("Registre des objets achetés", _TITLE)]
    if identity:
        story.append(Paragraph(escape(identity), _SUB))
    story.append(
        Paragraph(
            f"{len(register.rows)} ligne{'s' if len(register.rows) > 1 else ''}, "
            "par numéro d'ordre. Les lignes annulées sont conservées avec leur mention.",
            _SUB,
        )
    )
    story.append(Spacer(1, 4 * mm))

    data = [[Paragraph(escape(header), _BOLD) for header in HEADERS]]
    data += [
        [Paragraph(escape(cell), _BASE) for cell in _cells(row, euros)] for row in register.rows
    ]
    table = Table(data, colWidths=[width * mm for width in _WIDTHS], repeatRows=1)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 1), (-1, -1), 0.25, colors.HexColor("#cccccc")),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for index, row in enumerate(register.rows, start=1):
        if row.cancelled_at is not None:
            style.append(("TEXTCOLOR", (0, index), (-1, index), colors.HexColor("#888888")))
    table.setStyle(TableStyle(style))
    story.append(table)
    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
