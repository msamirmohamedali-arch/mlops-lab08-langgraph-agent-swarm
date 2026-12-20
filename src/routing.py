from __future__ import annotations

MAX_DEVELOPER_ATTEMPTS = 3


def choose_next_step(state: dict) -> str:
    """Route the shared state to the next specialist or terminate the run."""
    code = (state.get("current_code") or "").strip()
    status = state.get("review_status")
    attempts = int(state.get("revision_count", 0))

    if status == "approved":
        return "FINISH"
    if not code:
        return "Developer"
    if status in (None, "pending"):
        return "QA_Engineer"
    if status == "rejected":
        return "Developer" if attempts < MAX_DEVELOPER_ATTEMPTS else "FINISH"
    return "FINISH"
