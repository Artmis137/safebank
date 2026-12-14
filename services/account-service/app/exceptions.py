"""Exceptions métier.

La couche service lève ces exceptions sans rien savoir de HTTP.
C'est la couche web qui les traduit en codes HTTP (voir app/web/errors.py).
"""

from decimal import Decimal
from uuid import UUID


class DomainError(Exception):
    """Classe mère de toutes les erreurs métier de SafeBank."""


class AccountNotFoundError(DomainError):
    """Règle 1 : un compte du virement n'existe pas (404)."""

    def __init__(self, account_id: UUID) -> None:
        super().__init__(f"Compte {account_id} introuvable")
        self.account_id = account_id


class BusinessRuleError(DomainError):
    """Une règle métier est violée : la requête est bien formée mais refusée (422)."""


class InvalidAmountError(BusinessRuleError):
    """Règle 2 : montant nul, négatif ou avec plus de 2 décimales."""

    def __init__(self, amount: Decimal) -> None:
        super().__init__(f"Montant invalide : {amount} (strictement positif, 2 décimales max)")


class SameAccountTransferError(BusinessRuleError):
    """Règle 3 : virement d'un compte vers lui-même."""

    def __init__(self) -> None:
        super().__init__("Le compte source et le compte destination doivent être différents")


class InsufficientFundsError(BusinessRuleError):
    """Règle 4 : le solde du compte source ne couvre pas le montant."""

    def __init__(self, balance: Decimal, amount: Decimal) -> None:
        super().__init__(f"Solde insuffisant : {balance} disponible, {amount} demandé")


class FraudServiceUnavailableError(DomainError):
    """Règle 6 : fraud-service ne répond pas, aucun argent ne bouge (503)."""

    def __init__(self) -> None:
        super().__init__("Service anti-fraude indisponible, virement non effectué")
