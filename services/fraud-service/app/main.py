from fastapi import FastAPI

from app.web import score

app = FastAPI(
    title="SafeBank - Fraud Service",
    description="Score de risque des virements (Cloud Native, M1 MLSD).",
    version="0.1.0",
)

app.include_router(score.router)


@app.get("/health", tags=["monitoring"])
def health() -> dict[str, str]:
    """Sonde de santé appelée par Kubernetes (liveness/readiness probes)."""
    return {"status": "ok"}
