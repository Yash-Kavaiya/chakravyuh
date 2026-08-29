"""Typed contracts shared across every chakravyuh component.

This package holds **no logic** beyond validation — it is the single place the
canonical transaction schema, the enums, and the cross-component artifact models
are defined. Producers and consumers (data, generate, detect, fidelity, redteam,
loop, service, console) all import from here.
"""
