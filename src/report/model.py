from typing import Literal

from pydantic import BaseModel, Field


class KeyFinding(BaseModel):
    finding: str
    dimension: Literal["technical", "fundamental", "sentiment", "comprehensive"]


class RiskWarning(BaseModel):
    risk: str
    severity: Literal["HIGH", "MEDIUM", "LOW"]
    detail: str = ""


class DiagnosisReport(BaseModel):
    symbol: str
    name: str
    overall_score: int = Field(ge=0, le=100)
    technical_score: int = Field(ge=0, le=100)
    fundamental_score: int = Field(ge=0, le=100)
    sentiment_score: int = Field(ge=0, le=100)
    confidence: Literal["HIGH", "MEDIUM", "LOW"]
    summary: str
    key_findings: list[KeyFinding] = Field(default_factory=list)
    risk_warnings: list[RiskWarning] = Field(default_factory=list)
    data_quality_notes: str = ""
