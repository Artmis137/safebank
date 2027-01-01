"""Calcul du score de risque : règles anti-fraude v1.

Chaque règle déclenchée ajoute des points. Le total, plafonné à 100, donne la décision :
0-39 ALLOW, 40-69 REVIEW, 70-100 BLOCK.
"""

from decimal import Decimal

from app.dto.score import Decision, ScoreRequest, ScoreResponse

HIGH_AMOUNT = Decimal("1000")
HIGH_BALANCE_SHARE = Decimal("0.80")
MAX_RECENT_TRANSFERS = 3

REVIEW_THRESHOLD = 40
BLOCK_THRESHOLD = 70
MAX_SCORE = 100


class ScoreService:
    def score(self, request: ScoreRequest) -> ScoreResponse:
        points = 0
        reasons: list[str] = []

        if request.amount > HIGH_AMOUNT:
            points += 40
            reasons.append("montant supérieur à 1000 € (+40)")

        if request.amount > request.balance * HIGH_BALANCE_SHARE:
            points += 20
            reasons.append("montant supérieur à 80 % du solde (+20)")

        if request.recent_transfers > MAX_RECENT_TRANSFERS:
            points += 30
            reasons.append("plus de 3 virements en 10 minutes (+30)")

        if not request.known_beneficiary:
            points += 20
            reasons.append("premier virement vers ce bénéficiaire (+20)")

        total = min(points, MAX_SCORE)
        return ScoreResponse(score=total, decision=self._decide(total), reasons=reasons)

    @staticmethod
    def _decide(score: int) -> Decision:
        if score >= BLOCK_THRESHOLD:
            return Decision.BLOCK
        if score >= REVIEW_THRESHOLD:
            return Decision.REVIEW
        return Decision.ALLOW
