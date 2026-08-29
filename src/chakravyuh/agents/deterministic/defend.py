"""Defend-phase agents: Feature Smith, Trainer, Policy & Explain."""

from __future__ import annotations

import pandas as pd

from chakravyuh.agents.base import AgentContext, DeterministicAgent
from chakravyuh.agents.tasks import PolicyTask, TrainTask
from chakravyuh.detect.model import Detector
from chakravyuh.detect.train import ModelConfig, train_detector
from chakravyuh.features.pipeline import default_pipeline
from chakravyuh.schema.artifacts import FeatureSpec, ModelCard, ReasonCode

__all__ = ["FeatureSmithAgent", "PolicyExplainAgent", "TrainerAgent"]


class FeatureSmithAgent(DeterministicAgent):
    """Propose the feature set for this round by fitting the baseline pipeline.

    The deterministic stub proposes no deltas — it returns the concrete
    :class:`FeatureSpec` the baseline transformers yield on ``task`` (the frame).
    """

    name = "feature_smith"

    def act(self, task: pd.DataFrame, ctx: AgentContext) -> FeatureSpec:
        return default_pipeline().fit(task).feature_spec


class TrainerAgent(DeterministicAgent):
    """Train + calibrate the detector, persist it, return its ModelCard."""

    name = "trainer"

    def act(self, task: TrainTask, ctx: AgentContext) -> ModelCard:
        cfg_data = ctx.config.get("model", {})
        cfg = ModelConfig.model_validate(cfg_data) if cfg_data else ModelConfig()
        detector = train_detector(task.frame, cfg=cfg, pipeline=default_pipeline())
        metrics = detector.evaluate(task.frame)
        return detector.save(ctx.out_dir("models") / detector.version, metrics=metrics)


class PolicyExplainAgent(DeterministicAgent):
    """Load the trained detector and produce adverse-action reason codes."""

    name = "policy_explain"

    def act(self, task: PolicyTask, ctx: AgentContext) -> list[list[ReasonCode]]:
        detector = Detector.load(task.model_dir)
        return detector.explain(task.sample, top_k=task.top_k)
