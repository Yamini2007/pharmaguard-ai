from datetime import datetime
from pydantic import BaseModel, Field


class SignalCounts(BaseModel):
    a: int = Field(ge=0, description="Reports with drug exposure and outcome")
    b: int = Field(ge=0, description="Reports with drug exposure without outcome")
    c: int = Field(ge=0, description="Reports without exposure with outcome")
    d: int = Field(ge=0, description="Reports without exposure or outcome")


class RiskRequest(BaseModel):
    drugs: list[str] = Field(min_length=1, max_length=12)
    outcome: str = Field(min_length=2, max_length=200)
    reports: SignalCounts | None = None


class SignalMetrics(BaseModel):
    prr: float
    ror: float
    information_component: float
    bayesian_confidence: float
    signal_positive: bool


class RiskResponse(BaseModel):
    assessment_id: str
    drugs: list[str]
    outcome: str
    risk_score: float
    severity_score: float
    confidence_score: float
    metrics: SignalMetrics
    explanation: str
    clinical_notice: str


class FdaReport(BaseModel):
    safetyreportid: str
    receivedate: str | None = None
    serious: bool = False
    reactions: list[str]
    drugs: list[str]


class AssistantRequest(BaseModel):
    message: str = Field(min_length=2, max_length=4000)
    medications: list[str] = Field(default_factory=list, max_length=12)


class AssistantResponse(BaseModel):
    answer: str
    safety_notice: str
    suggested_actions: list[str]


class AuthRegister(BaseModel):
    email: str
    password: str = Field(min_length=12, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TrendPoint(BaseModel):
    month: str
    reports: int
