"""The 11 roles as deterministic Python — thin wrappers over the pipeline modules."""

from chakravyuh.agents.deterministic.arbitrate import EvasionAgentDet, RefereeAgent
from chakravyuh.agents.deterministic.defend import (
    FeatureSmithAgent,
    PolicyExplainAgent,
    TrainerAgent,
)
from chakravyuh.agents.deterministic.generate import (
    FidelityAuditorAgent,
    ScenarioArchitectAgent,
    SynthesistAgent,
)
from chakravyuh.agents.deterministic.identify import CriticAgent, GrounderAgent, ScoutAgent

__all__ = [
    "CriticAgent",
    "EvasionAgentDet",
    "FeatureSmithAgent",
    "FidelityAuditorAgent",
    "GrounderAgent",
    "PolicyExplainAgent",
    "RefereeAgent",
    "ScenarioArchitectAgent",
    "ScoutAgent",
    "SynthesistAgent",
    "TrainerAgent",
]

DETERMINISTIC_AGENTS = {
    "scout": ScoutAgent,
    "grounder": GrounderAgent,
    "critic": CriticAgent,
    "scenario_architect": ScenarioArchitectAgent,
    "synthesist": SynthesistAgent,
    "fidelity_auditor": FidelityAuditorAgent,
    "feature_smith": FeatureSmithAgent,
    "trainer": TrainerAgent,
    "policy_explain": PolicyExplainAgent,
    "evasion_agent": EvasionAgentDet,
    "referee": RefereeAgent,
}
