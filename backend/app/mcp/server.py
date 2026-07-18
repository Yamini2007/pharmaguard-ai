"""FastMCP server exposing traceable clinical-decision-support tools."""
from __future__ import annotations
import asyncio
from io import BytesIO
import base64
import httpx
from fastmcp import FastMCP
from app.schemas.risk import RiskResponse, SignalMetrics
from app.services.analytics import build_metrics, risk_prediction, severity_prediction
from app.services.assistant import NOTICE, respond
from app.services.faers import FaersClient, approximate_contingency
from app.services.pdf import generate_risk_pdf

mcp = FastMCP("PharmaGuard AI", instructions="All output is clinical decision support, not diagnosis or prescribing advice.")


def _metrics(a: int, b: int, c: int, d: int) -> dict:
    result = build_metrics(a, b, c, d)
    return {"prr": result.prr, "ror": result.ror, "information_component": result.information_component, "bayesian_confidence": result.bayesian_confidence, "signal_positive": result.signal_positive}


@mcp.tool()
def calculate_PRR(a: int, b: int, c: int, d: int) -> dict:
    """Calculate proportional reporting ratio from a 2x2 report table."""
    return {"prr": _metrics(a, b, c, d)["prr"], "method": "Haldane-Anscombe correction for sparse cells"}


@mcp.tool()
def calculate_ROR(a: int, b: int, c: int, d: int) -> dict:
    """Calculate reporting odds ratio from a 2x2 report table."""
    return {"ror": _metrics(a, b, c, d)["ror"], "method": "Haldane-Anscombe correction for sparse cells"}


@mcp.tool()
async def fetch_FAERS_reports(drugs: list[str], outcome: str, limit: int = 30) -> list[dict]:
    """Fetch normalized public adverse-event reports from openFDA FAERS."""
    return [report.model_dump() for report in await FaersClient().fetch_reports(drugs, outcome, limit)]


@mcp.tool()
async def score_interaction_risk(drugs: list[str], outcome: str) -> dict:
    """Score a medication/outcome signal using FAERS-derived counts and transparent metrics."""
    reports = await FaersClient().fetch_reports(drugs, outcome)
    a, b, c, d = (await FaersClient().contingency(drugs, outcome)) or approximate_contingency(reports)
    metrics = build_metrics(a, b, c, d)
    return {"drugs": drugs, "outcome": outcome, "report_count": len(reports), "risk_score": risk_prediction(metrics, len(reports)), "severity_score": severity_prediction(outcome, sum(r.serious for r in reports), len(reports)), "metrics": _metrics(a, b, c, d), "notice": NOTICE}


@mcp.tool()
async def predict_adverse_events(drugs: list[str]) -> dict:
    """Return commonly reported reaction candidates for a drug set from a broad FAERS query."""
    reports = await FaersClient().fetch_reports(drugs, "DRUG INEFFECTIVE", 100)
    frequencies: dict[str, int] = {}
    for report in reports:
        for reaction in report.reactions:
            frequencies[reaction] = frequencies.get(reaction, 0) + 1
    return {"drugs": drugs, "candidates": sorted(frequencies.items(), key=lambda item: item[1], reverse=True)[:10], "notice": "Candidates are reported events, not predictions of what will happen to a person."}


@mcp.tool()
def explain_interaction_AI(drugs: list[str], outcome: str, risk_score: float, metrics: dict) -> dict:
    """Generate a plain-language, evidence-aware explanation of an interaction signal."""
    signal = "elevated" if risk_score >= 60 else "limited or moderate"
    return {"explanation": f"The {outcome} signal for {', '.join(drugs)} is {signal} (risk score {risk_score}/100). PRR {metrics.get('prr')} and ROR {metrics.get('ror')} compare reporting frequency with a background rate; they cannot establish cause and effect.", "next_steps": ["Verify exact products and doses", "Review with a pharmacist or prescriber", "Escalate acute severe symptoms urgently"], "notice": NOTICE}


@mcp.tool()
async def compare_drugs(drug_a: str, drug_b: str, outcome: str) -> dict:
    """Compare two drugs' reported signal scores for the same outcome."""
    left, right = await asyncio.gather(score_interaction_risk([drug_a], outcome), score_interaction_risk([drug_b], outcome))
    return {"outcome": outcome, "comparison": {drug_a: left, drug_b: right}, "interpretation": "Differences can reflect reporting, indication, or exposure differences—not comparative safety."}


@mcp.tool()
async def generate_pdf_report(drugs: list[str], outcome: str) -> dict:
    """Generate a base64-encoded PDF risk report for secure caller-managed delivery."""
    score = await score_interaction_risk(drugs, outcome)
    assessment = RiskResponse(assessment_id="mcp-preview", drugs=drugs, outcome=outcome, risk_score=score["risk_score"], severity_score=score["severity_score"], confidence_score=score["metrics"]["bayesian_confidence"], metrics=SignalMetrics(**score["metrics"]), explanation="Generated through the PharmaGuard MCP decision-support workflow.", clinical_notice=NOTICE)
    return {"filename": "pharmaguard-risk-report.pdf", "content_base64": base64.b64encode(generate_risk_pdf(assessment)).decode(), "media_type": "application/pdf"}


@mcp.tool()
async def get_pubmed_research(query: str, limit: int = 5) -> dict:
    """Find current PubMed citations using NCBI's public E-utilities API."""
    async with httpx.AsyncClient(timeout=15) as client:
        search = await client.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi", params={"db": "pubmed", "term": query, "retmax": min(limit, 20), "retmode": "json"})
        search.raise_for_status()
        ids = search.json()["esearchresult"].get("idlist", [])
        if not ids:
            return {"query": query, "articles": []}
        summary = await client.get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi", params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"})
        summary.raise_for_status()
    data = summary.json()["result"]
    return {"query": query, "articles": [{"pmid": item, "title": data[item].get("title"), "journal": data[item].get("fulljournalname"), "pubdate": data[item].get("pubdate")} for item in ids]}


@mcp.tool()
async def get_black_box_warning(drug: str) -> dict:
    """Search FDA drug-label boxed warnings for a named product."""
    url = "https://api.fda.gov/drug/label.json"
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(url, params={"search": f'openfda.brand_name:"{drug.upper()}" OR openfda.generic_name:"{drug.upper()}"', "limit": 1})
    if response.status_code == 404:
        return {"drug": drug, "boxed_warning": None, "source": "openFDA drug label"}
    response.raise_for_status()
    item = response.json()["results"][0]
    return {"drug": drug, "boxed_warning": item.get("boxed_warning", []), "source": "openFDA drug label", "notice": "Confirm current labeling and patient-specific applicability with a clinician."}


@mcp.tool()
async def generate_medical_report(patient_context: str, medications: list[str]) -> dict:
    """Draft a clinician-review report; never a diagnosis or a signed medical record."""
    assistant = respond(patient_context, medications)
    return {"report_type": "clinician-review draft", "medications": medications, "summary": assistant.answer, "recommendations": assistant.suggested_actions, "required_review": True, "notice": NOTICE}


if __name__ == "__main__":
    mcp.run()
