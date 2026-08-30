"""FastAPI wiring. Imports ``detect`` + ``schema`` + ``service`` only — no LLM, no loop."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException

from chakravyuh.schema.artifacts import ModelCard
from chakravyuh.service.contracts import ScoreRequest, ScoreResponse
from chakravyuh.service.scorer import Scorer

__all__ = ["create_app", "latest_model_dir"]


def latest_model_dir(models_root: Path) -> Path:
    candidates = sorted(p for p in Path(models_root).glob("*/") if (p / "model.onnx").exists())
    if not candidates:
        raise FileNotFoundError(f"no serialised model with model.onnx under {models_root}")
    return candidates[-1]


def create_app(model_dir: Path) -> FastAPI:
    app = FastAPI(title="chakravyuh scorer", version="1")
    scorer = Scorer(Path(model_dir))

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok", "model_version": scorer.model_version}

    @app.get("/model")
    def model() -> ModelCard:
        return scorer.card()

    @app.post("/score")
    def score(request: ScoreRequest) -> ScoreResponse:
        try:
            return scorer.score(request.record)
        except (KeyError, ValueError, TypeError) as exc:
            raise HTTPException(status_code=422, detail=f"bad record: {exc}") from exc

    return app
