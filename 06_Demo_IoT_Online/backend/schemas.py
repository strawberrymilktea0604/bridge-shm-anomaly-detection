# -*- coding: utf-8 -*-
"""Pydantic schemas cho API dieu khien `/api/control`."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ControlRequest(BaseModel):
    tab: Literal["bridge", "wtg3"]
    action: Literal["start", "pause", "reset", "configure"]
    scenario: str | None = None
    speed: float | None = Field(default=None, ge=0.5, le=4.0)
    pre_roll: bool | None = None
    segment: str | None = None
    rate_hz: float | None = Field(default=None, ge=1.0, le=60.0)
    feature_set: str | None = None
    model: str | None = None
