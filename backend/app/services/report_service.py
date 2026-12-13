import io
from datetime import datetime, timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from app.models.detection import DetectionRecord


def generate_analysis_pdf_bytes(record: DetectionRecord, report_code: str) -> bytes:
    """Generate a structured TruthLens PDF analysis report using ReportLab."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=40, rightMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "TLTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#4F46E5"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "TLH2",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle("TLBody", parent=styles["Normal"], fontSize=9.5, leading=13)

    story = []
    story.append(Paragraph("TruthLens – Digital Trust & Safety Analysis Report", title_style))
    story.append(Paragraph("Detect. Verify. Explain. Protect.", styles["Italic"]))
    story.append(Spacer(1, 10))

    meta_rows = [
        ["Report Code", report_code],
        ["Analysis ID", record.analysis_uid or f"TL-{record.id}"],
        ["Generated At (UTC)", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")],
        ["Content Modality", record.modality.upper()],
        ["Analyzed Summary", (record.input_summary or "")[:140]],
        ["Fraud Risk Assessment", record.fraud_risk_level or record.risk_level],
        ["Manipulation Risk Assessment", record.manipulation_risk_level or record.media_manipulation_status or "Not Applicable"],
        ["Potential Scam Category", record.fraud_category],
        ["Model & Availability", f"{record.model_name or 'N/A'} ({record.model_availability or 'Active'})"],
        ["Provenance Status", record.provenance_status or "Not Applicable"],
    ]
    tbl = Table(meta_rows, colWidths=[165, 345])
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
            ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0F172A")),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(tbl)

    story.append(Paragraph("Risk Explanation", h2_style))
    story.append(Paragraph(record.explanation or "No explanation available.", body_style))

    if record.limitations:
        story.append(Paragraph("Model Limitations", h2_style))
        story.append(Paragraph(record.limitations, body_style))

    if record.indicators:
        story.append(Paragraph(f"Detected Evidence ({len(record.indicators)})", h2_style))
        ev_rows = [["Severity", "Modality", "Indicator & Explanation", "Time"]]
        for ind in record.indicators[:20]:
            ts = f"{ind.timestamp_seconds}s" if ind.timestamp_seconds is not None else "-"
            ev_rows.append([
                ind.severity.upper(),
                ind.source_modality or record.modality,
                f"{ind.description[:140]}",
                ts,
            ])
        ev_tbl = Table(ev_rows, colWidths=[58, 78, 324, 50])
        ev_tbl.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E293B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4),
            ])
        )
        story.append(ev_tbl)

    if record.precautions:
        story.append(Paragraph("Recommended Actions", h2_style))
        for p in record.precautions:
            story.append(Paragraph(f"• {p}", body_style))

    if record.legal_references:
        story.append(Paragraph("Potentially Relevant Legal References (Awareness Only)", h2_style))
        for lr in record.legal_references:
            story.append(
                Paragraph(
                    f"• {lr.get('section_code', '')}: {lr.get('title', '')} ({lr.get('official_source_url', '')})",
                    body_style,
                )
            )

    story.append(Paragraph("Official Cybercrime Reporting Resources", h2_style))
    story.append(Paragraph("• National Cyber Financial Fraud Helpline: 1930", body_style))
    story.append(Paragraph("• National Cyber Crime Reporting Portal: https://cybercrime.gov.in/", body_style))
    story.append(Spacer(1, 10))
    story.append(
        Paragraph(
            "<b>Disclaimer:</b> This report is an AI-assisted risk assessment generated by TruthLens for informational and awareness purposes only. It is not certified forensic or legal proof, and a Low Risk result does not guarantee safety.",
            body_style,
        )
    )

    doc.build(story)
    return buf.getvalue()
