"""Typology injectors — one per attack family, dispatched by taxonomy class.

Each injector takes a legit baseline frame and returns ``n`` labelled fraud rows
carrying the vector's declared signature. Structurally interesting families
(mule layering, card testing) have bespoke injectors; the rest use the generic
signature-driven one.
"""

from __future__ import annotations

from chakravyuh.generate.spec import attack_class_of
from chakravyuh.generate.typologies.base import GenericSignatureInjector, Typology
from chakravyuh.generate.typologies.card_testing import CardTestingInjector
from chakravyuh.generate.typologies.mule import MuleInjector
from chakravyuh.schema.enums import AttackClass
from chakravyuh.schema.genome import AttackVector

__all__ = [
    "CardTestingInjector",
    "GenericSignatureInjector",
    "MuleInjector",
    "Typology",
    "injector_for",
]

_MULE_CLASSES = {AttackClass.I3}
_CARD_TESTING_CLASSES = {AttackClass.G1}


def injector_for(vector: AttackVector) -> Typology:
    """Pick the injector for ``vector`` based on its PRD taxonomy class."""

    cls = attack_class_of(vector)
    if cls in _MULE_CLASSES:
        return MuleInjector()
    if cls in _CARD_TESTING_CLASSES:
        return CardTestingInjector()
    return GenericSignatureInjector()
