"""Contract-lock tests for the schema enums.

Every other module keys off these member names and string values; a rename or
dropped member is a breaking change and must fail loudly here.
"""

from __future__ import annotations

import pytest

from chakravyuh.schema import enums


@pytest.mark.parametrize(
    ("enum_cls", "expected_values"),
    [
        (enums.Rail, {"UPI", "IMPS", "NEFT", "RTGS", "CARD", "AEPS"}),
        (enums.Channel, {"COLLECT", "INTENT", "QR", "MANDATE", "CNP", "POS"}),
        (enums.AuthType, {"PIN", "OTP", "BIOMETRIC", "FRICTIONLESS"}),
        (enums.Label, {"FRAUD", "LEGIT"}),
        (enums.GenomeStatus, {"SEEDED", "SIMULATED", "DEFENDED", "EVADING"}),
        (enums.GenomeTarget, {"RAIL", "MESH"}),
    ],
)
def test_enum_membership_is_exactly(
    enum_cls: type[enums.StrEnum], expected_values: set[str]
) -> None:
    assert {member.value for member in enum_cls} == expected_values


def test_enums_are_string_valued() -> None:
    # str-subclassed so pandas columns and JSON stay human-readable.
    assert enums.Rail.UPI == "UPI"
    assert isinstance(enums.Rail.UPI, str)
    assert enums.GenomeStatus.EVADING.value == "EVADING"


def test_attack_class_covers_taxonomy_families_and_none() -> None:
    values = {m.value for m in enums.AttackClass}
    # India rails I1..I9, global card G1..G8, agentic amplifiers X1..X7, plus NONE for legit rows.
    for i in range(1, 10):
        assert f"I{i}" in values
    for g in range(1, 9):
        assert f"G{g}" in values
    for x in range(1, 8):
        assert f"X{x}" in values
    assert "NONE" in values
    assert "UNKNOWN" in values


def test_amplifier_is_x1_to_x7() -> None:
    assert {m.value for m in enums.Amplifier} == {f"X{n}" for n in range(1, 8)}


def test_legal_genome_transitions_form_the_documented_lifecycle() -> None:
    gs = enums.GenomeStatus
    assert enums.can_transition(gs.SEEDED, gs.SIMULATED)
    assert enums.can_transition(gs.SIMULATED, gs.DEFENDED)
    assert enums.can_transition(gs.DEFENDED, gs.EVADING)
    assert enums.can_transition(gs.EVADING, gs.DEFENDED)  # re-defended after a losing round
    # illegal jumps
    assert not enums.can_transition(gs.SEEDED, gs.DEFENDED)
    assert not enums.can_transition(gs.SEEDED, gs.EVADING)
    assert not enums.can_transition(gs.DEFENDED, gs.SEEDED)
    assert not enums.can_transition(gs.SIMULATED, gs.SEEDED)
