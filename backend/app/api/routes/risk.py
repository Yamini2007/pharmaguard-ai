import uuid
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import current_user
from app.db.session import get_session
from app.models.entities import RiskAssessment, User
from app.schemas.risk import AssistantRequest, AssistantResponse, RiskRequest, RiskResponse, SignalMetrics
from app.services.analytics import build_metrics, risk_prediction, severity_prediction
from app.services.assistant import NOTICE, respond_with_ai
from app.services.faers import FaersClient, approximate_contingency
from app.services.pdf import generate_risk_pdf

router = APIRouter(tags=["risk intelligence"])


async def create_assessment(payload: RiskRequest, session: AsyncSession, user: User | None = None) -> RiskResponse:
    reports = await FaersClient().fetch_reports(payload.drugs, payload.outcome)
    real_counts = await FaersClient().contingency(payload.drugs, payload.outcome) if not payload.reports else None
    a, b, c, d = payload.reports.model_dump().values() if payload.reports else (real_counts or approximate_contingency(reports))
    metrics = build_metrics(a, b, c, d)
    severe = sum(report.serious for report in reports)
    risk = risk_prediction(metrics, len(reports))
    severity = severity_prediction(payload.outcome, severe, len(reports))
    explanation = (f"The signal has PRR {metrics.prr}, ROR {metrics.ror}, and information component {metrics.information_component}. "
                   f"It is based on {len(reports)} matching FAERS reports retrieved in this query. "
                   "This is a disproportionality signal, not evidence of a causal interaction.")
    record = RiskAssessment(id=str(uuid.uuid4()), user_id=user.id if user else None, drugs=payload.drugs, outcome=payload.outcome,
                            risk_score=risk, severity_score=severity, confidence_score=metrics.bayesian_confidence,
                            metrics={"prr": metrics.prr, "ror": metrics.ror, "information_component": metrics.information_component, "bayesian_confidence": metrics.bayesian_confidence, "signal_positive": metrics.signal_positive}, explanation=explanation)
    session.add(record)
    await session.commit()
    return RiskResponse(assessment_id=record.id, drugs=payload.drugs, outcome=payload.outcome, risk_score=risk, severity_score=severity,
                        confidence_score=metrics.bayesian_confidence, metrics=SignalMetrics(**record.metrics), explanation=explanation, clinical_notice=NOTICE)


@router.post("/risk/score", response_model=RiskResponse)
async def score_risk(payload: RiskRequest, session: AsyncSession = Depends(get_session), user: User | None = Depends(current_user)):
    return await create_assessment(payload, session, user)


@router.post("/assistant/chat", response_model=AssistantResponse)
async def medical_assistant(payload: AssistantRequest):
    return await respond_with_ai(payload.message, payload.medications)


@router.get("/faers/reports")
async def faers_reports(drugs: str, outcome: str, limit: int = 30):
    return await FaersClient().fetch_reports(drugs.split(","), outcome, limit)


@router.post("/risk/report.pdf")
async def risk_pdf(payload: RiskRequest, session: AsyncSession = Depends(get_session), user: User | None = Depends(current_user)):
    assessment = await create_assessment(payload, session, user)
    return Response(generate_risk_pdf(assessment), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=pharmaguard-risk-report.pdf"})


@router.post("/ocr/prescription")
async def ocr_prescription():
    # Implemented as a separate upload endpoint below to avoid accepting arbitrary data in JSON APIs.
    raise HTTPException(501, "Use multipart endpoint /api/v1/ocr/prescription/upload")
