from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from app.schemas.risk import RiskResponse


def generate_risk_pdf(assessment: RiskResponse) -> bytes:
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=letter, title="PharmaGuard AI Risk Intelligence Report")
    styles = getSampleStyleSheet()
    blocks = [Paragraph("PharmaGuard AI — Risk Intelligence Report", styles["Title"])]
    for content in [
        f"<b>Medication exposure:</b> {', '.join(assessment.drugs)}",
        f"<b>Outcome:</b> {assessment.outcome}",
        f"<b>Risk score:</b> {assessment.risk_score}/100 | <b>Severity:</b> {assessment.severity_score}/100 | <b>Confidence:</b> {assessment.confidence_score}/100",
        f"<b>PRR:</b> {assessment.metrics.prr} | <b>ROR:</b> {assessment.metrics.ror} | <b>Information component:</b> {assessment.metrics.information_component}",
        assessment.explanation,
        assessment.clinical_notice,
    ]:
        blocks.extend([Spacer(1, 10), Paragraph(content, styles["BodyText"])])
    doc.build(blocks)
    return stream.getvalue()
