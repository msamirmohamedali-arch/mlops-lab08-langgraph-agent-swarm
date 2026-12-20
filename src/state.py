from __future__ import annotations

import operator
from typing import Annotated, Literal, TypedDict


class SwarmState(TypedDict, total=False):
    """Shared, checkpointed state passed between the supervisor and specialists."""

    task: str
    current_code: str
    feedback: str
    review_status: Literal["pending", "approved", "rejected"]
    revision_count: int
    next_step: str
    final_status: str
    review: str
    logs: Annotated[list[str], operator.add]
