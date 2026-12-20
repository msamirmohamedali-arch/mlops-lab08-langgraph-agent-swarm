from __future__ import annotations

import ast
import os
import re

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, SystemMessage

from .routing import MAX_DEVELOPER_ATTEMPTS, choose_next_step

DEVELOPER_MODEL = os.getenv("OLLAMA_DEVELOPER_MODEL", "qwen2.5-coder:1.5b")
QA_MODEL = os.getenv("OLLAMA_QA_MODEL", "qwen2.5-coder:1.5b")

# Separate model clients and role instructions make the two nodes distinct specialists.
# They may share one small model by default; set the two environment variables to use
# different Ollama models on hardware that can run them.
_developer_llm = ChatOllama(model=DEVELOPER_MODEL, temperature=0, num_predict=256)
_qa_llm = ChatOllama(model=QA_MODEL, temperature=0, num_predict=256)


def supervisor_node(state: dict) -> dict:
    """A deterministic project manager: it routes work, but writes no code."""
    destination = choose_next_step(state)
    log = f"[Supervisor] Routed current state to {destination}."
    update: dict = {"next_step": destination, "logs": [log]}
    if destination == "FINISH":
        final_status = "approved" if state.get("review_status") == "approved" else "needs_revision"
        update["final_status"] = final_status
        update["logs"] = [f"[Supervisor] Workflow complete: {final_status}."]
    return update


def _extract_python(text: str) -> str:
    """Remove an optional Markdown fence from a model response."""
    match = re.search(r"```(?:python)?\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1).strip() if match else text.strip()


def developer_node(state: dict) -> dict:
    """Create a first draft or revise it using QA feedback."""
    task = state["task"]
    previous_code = state.get("current_code", "")
    feedback = state.get("feedback", "")
    attempt = int(state.get("revision_count", 0)) + 1

    if previous_code and feedback:
        user_prompt = (
            f"Original task:\n{task}\n\nCurrent code:\n{previous_code}\n\n"
            f"QA feedback to address:\n{feedback}\n\n"
            "Return the complete corrected Python source only."
        )
        action = f"Revised the implementation (attempt {attempt}) using QA feedback."
    else:
        user_prompt = (
            f"Implement this Python programming task:\n{task}\n\n"
            "Return exactly one concise Python function, no more than 8 lines. "
            "Do not add tests, examples, comments, or Markdown fences. Stop immediately after the return statement."
        )
        action = "Produced the initial implementation draft."

    response = _developer_llm.invoke(
        [
            SystemMessage(
                content=(
                    "You are the Developer specialist on a software team. Write correct, "
                    "readable Python that directly satisfies the task. Return source code only."
                )
            ),
            HumanMessage(content=user_prompt),
        ]
    )
    code = _extract_python(str(response.content))
    # Parse-only validation is safe and catches malformed Python without executing generated code.
    try:
        ast.parse(code)
        feedback_after_parse = ""
        status = "pending"
        log = f"[Developer] {action} Python syntax parsed successfully."
    except SyntaxError as exc:
        feedback_after_parse = f"Python syntax error at line {exc.lineno}: {exc.msg}"
        status = "pending"
        log = f"[Developer] {action} Draft has a syntax error; routing it to QA for feedback."

    return {
        "current_code": code,
        "revision_count": attempt,
        "review_status": status,
        "feedback": feedback_after_parse,
        "logs": [log],
    }


def qa_node(state: dict) -> dict:
    """Review code against the request; syntax is checked locally, never executed."""
    code = state.get("current_code", "")
    task = state["task"]
    try:
        ast.parse(code)
    except SyntaxError as exc:
        review = f"REJECTED: Syntax error on line {exc.lineno}: {exc.msg}. Return valid Python."
        return {
            "review_status": "rejected",
            "feedback": review,
            "review": review,
            "logs": ["[QA_Engineer] Rejected the draft: Python syntax check failed."],
        }

    response = _qa_llm.invoke(
        [
            SystemMessage(
                content=(
                    "You are the independent QA Engineer. Review the code for correctness, "
                    "edge cases, and whether it fulfills the task. Do not rewrite the code. "
                    "Your first line MUST be exactly APPROVED or REJECTED. If rejected, give "
                    "specific actionable feedback after that first line. Approve only when "
                    "the code is syntactically valid and reasonably satisfies the request."
                )
            ),
            HumanMessage(content=f"TASK:\n{task}\n\nCODE TO REVIEW:\n{code}"),
        ]
    )
    review_text = str(response.content).strip()
    first_line = review_text.splitlines()[0].strip().upper() if review_text else ""
    approved = first_line.startswith("APPROVED")
    status = "approved" if approved else "rejected"
    feedback = "" if approved else review_text
    log = (
        "[QA_Engineer] Approved the draft after syntax and task review."
        if approved
        else "[QA_Engineer] Rejected the draft and returned feedback to the Developer."
    )
    return {
        "review_status": status,
        "feedback": feedback,
        "review": review_text,
        "logs": [log],
    }


def route_from_supervisor(state: dict) -> str:
    """LangGraph conditional-edge function; route value is set by Supervisor."""
    return state.get("next_step") or choose_next_step(state)
