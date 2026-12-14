"""Route POST /score."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.dto.score import ScoreRequest, ScoreResponse
from app.service.score_service import ScoreService

router = APIRouter(tags=["fraud"])


def get_score_service() -> ScoreService:
    return ScoreService()


@router.post("/score", response_model=ScoreResponse)
def score(
    request: ScoreRequest, service: Annotated[ScoreService, Depends(get_score_service)]
) -> ScoreResponse:
    """Renvoie le score de risque d'un virement et la décision ALLOW / REVIEW / BLOCK."""
    return service.score(request)
