"""Contrat d'API de POST /score (identique au futur contrat gRPC ScoreRequest/ScoreResponse)."""

from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field


class Decision(StrEnum):
    ALLOW = "ALLOW"  # score 0-39 : le virement est exécuté
    REVIEW = "REVIEW"  # score 40-69 : virement mis en attente
    BLOCK = "BLOCK"  # score 70-100 : virement refusé


class ScoreRequest(BaseModel):
    amount: Decimal = Field(gt=0, examples=["150.00"])
    balance: Decimal = Field(ge=0, examples=["1000.00"])
    recent_transfers: int = Field(ge=0, description="Virements émis ces 10 dernières minutes")
    known_beneficiary: bool = Field(description="Le compte a déjà viré vers ce bénéficiaire")


class ScoreResponse(BaseModel):
    score: int = Field(ge=0, le=100)
    decision: Decision
    reasons: list[str]
