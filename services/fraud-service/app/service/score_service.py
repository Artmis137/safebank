"""Calcul du score de risque.

Version 0.1.0 : service minimal qui accepte tout. Il sert à prouver que
account-service appelle bien fraud-service (palier 14/20). Les règles v1
(montant > 1000, > 80 % du solde, > 3 virements en 10 min, nouveau bénéficiaire)
viendront remplacer le corps de score() sans changer le contrat d'API.
"""

from app.dto.score import Decision, ScoreRequest, ScoreResponse


class ScoreService:
    def score(self, request: ScoreRequest) -> ScoreResponse:
        return ScoreResponse(
            score=0,
            decision=Decision.ALLOW,
            reasons=["hello from fraud-service : règles v1 à venir"],
        )
