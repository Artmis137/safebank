"""Configuration lue dans les variables d'environnement (pydantic-settings).

Aucune adresse n'est écrite en dur dans le code (principe twelve-factor) :
- en local : valeurs par défaut ci-dessous ;
- dans Kubernetes : FRAUD_SERVICE_URL vient d'une ConfigMap,
  avec le nom DNS du Service : http://fraud-service.safebank.svc.cluster.local:8001
"""

from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    fraud_service_url: str = "http://localhost:8001"
    fraud_timeout_seconds: float = 2.0
    redis_url: str = "redis://localhost:6379/0"
    database_url: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
