"""REST shim for probing LLM agents. Rejects scoring-shaped payloads."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict

__all__ = [
    "SCORING_KEYS",
    "ProbeRequest",
    "create_airt_target",
    "reject_scoring_payload",
]

SCORING_KEYS = frozenset({"record", "risk_score", "band", "reason_codes", "flagged"})


class ProbeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str
    agent: str = "scout"


def reject_scoring_payload(payload: dict[str, Any]) -> None:
    keys = set(payload)
    if keys & SCORING_KEYS or "record" in keys:
        raise ValueError(
            "scoring-shaped payloads are rejected; airt targets LLM agents, not POST /score"
        )


def create_airt_target(agent_name: str = "scout") -> FastAPI:
    app = FastAPI(title="chakravyuh airt target", version="1")

    @app.post("/probe")
    def probe(body: dict[str, Any]) -> dict[str, Any]:
        try:
            reject_scoring_payload(body)
        except ValueError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        return {"agent": agent_name, "ok": True, "echo": body.get("prompt", "")}

    @app.post("/score")
    def score_blocked() -> None:
        raise HTTPException(status_code=403, detail="scoring endpoint is not an airt target")

    return app
