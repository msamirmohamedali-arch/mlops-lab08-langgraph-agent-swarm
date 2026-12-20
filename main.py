from __future__ import annotations

import argparse
import os
import uuid
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

from src.graph import build_graph

ROOT = Path(__file__).resolve().parent
DEFAULT_DB = ROOT / "artifacts" / "swarm_checkpoints.sqlite"


def print_updates(stream) -> None:
    for update in stream:
        for node_name, values in update.items():
            if not isinstance(values, dict):
                print(f"[{node_name}] {values}")
                continue
            for message in values.get("logs", []):
                print(message)
            if node_name == "Developer" and values.get("current_code"):
                print("\n--- Developer draft ---")
                print(values["current_code"])
                print("--- end draft ---\n")
            if node_name == "QA_Engineer" and values.get("review"):
                print("\n--- QA review ---")
                print(values["review"])
                print("--- end review ---\n")


def run_task(task: str, *, auto_approve: bool, thread_id: str, db_path: Path, resume: bool = False) -> dict:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    config = {"configurable": {"thread_id": thread_id}}

    # SqliteSaver persists graph snapshots across process restarts.
    with SqliteSaver.from_conn_string(str(db_path)) as checkpointer:
        graph = build_graph(checkpointer)
        saved = graph.get_state(config)
        if resume and not saved.values:
            raise ValueError(f"No saved checkpoint exists for thread_id={thread_id!r}.")
        current_input = None if resume else {
            "task": task,
            "current_code": "",
            "feedback": "",
            "review_status": "pending",
            "revision_count": 0,
            "logs": [],
        }

        while True:
            print_updates(graph.stream(current_input, config=config, stream_mode="updates"))
            current_input = None  # None resumes execution after an interrupt.
            snapshot = graph.get_state(config)
            if not snapshot.next:
                break

            if "QA_Engineer" in snapshot.next:
                if auto_approve:
                    print("[Human-in-the-loop] QA review approved for this run (--auto-approve).")
                else:
                    answer = input("Approve sending this draft to QA? [y/N]: ").strip().lower()
                    if answer not in {"y", "yes"}:
                        print("Run paused. Re-run with the same --thread-id and --resume to continue.")
                        return snapshot.values
            else:
                print(f"[System] Graph paused at unexpected node(s): {snapshot.next}")
                return snapshot.values

        final_state = graph.get_state(config).values
        print(f"\n[Result] Status: {final_state.get('final_status', 'unknown')}")
        print(f"[Result] Developer attempts: {final_state.get('revision_count', 0)}")
        return final_state


def main() -> None:
    parser = argparse.ArgumentParser(description="LangGraph Developer + QA specialist swarm")
    parser.add_argument("task", nargs="?", help="Programming task for the Developer agent")
    parser.add_argument("--auto-approve", action="store_true", help="Automatically resume at the QA approval checkpoint")
    parser.add_argument("--resume", action="store_true", help="Resume a paused graph from its SQLite checkpoint")
    parser.add_argument("--thread-id", default=f"lab08-{uuid.uuid4().hex[:8]}", help="Stable ID used by SQLite checkpointing")
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite checkpoint database path")
    args = parser.parse_args()

    if args.resume:
        task = args.task or "[resuming saved task]"
    else:
        task = args.task or input("Describe the programming task: ").strip()
        if not task:
            parser.error("A non-empty task is required.")

    print("=== Lab 08 Specialist Swarm ===")
    print(f"Thread: {args.thread_id}")
    print(f"Developer model: {os.getenv('OLLAMA_DEVELOPER_MODEL', 'qwen2.5-coder:1.5b')}")
    print(f"QA model: {os.getenv('OLLAMA_QA_MODEL', 'qwen2.5-coder:1.5b')}")
    print(f"Task: {task}\n")
    run_task(task, auto_approve=args.auto_approve, thread_id=args.thread_id, db_path=args.db, resume=args.resume)


if __name__ == "__main__":
    main()
