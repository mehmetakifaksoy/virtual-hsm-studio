"""Immutable instructions for the local, guided PKCS#11 laboratory."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LabStep:
    id: str
    title: str
    instructions: tuple[str, ...]
    expected_result: str
    action: str = ""


@dataclass(frozen=True)
class LabDefinition:
    id: str
    title: str
    summary: str
    duration_minutes: int
    steps: tuple[LabStep, ...]
