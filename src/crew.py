"""
crew.py — Assembles and runs the DataSherlock CrewAI pipeline.
"""

import os
os.environ["PYTHONUTF8"] = "1"          # Force UTF-8 on Windows for all file I/O
os.environ["PYTHONIOENCODING"] = "utf-8"
from pathlib import Path
from crewai import Crew, Process

from src.agents import build_agents
from src.tasks import build_tasks
from src.rl_feedback import score_output, print_rl_summary


def run_crew(csv_path: str = "data/sales_data.csv") -> str:
    """
    Main entry point. Builds agents and tasks, runs the crew,
    scores outputs via RL feedback, and returns the final result.
    """

    csv_abs = str(Path(csv_path).resolve())
    Path("outputs").mkdir(exist_ok=True)

    print("\n" + "="*60)
    print("  DataSherlock — Multi-Agent Data Analysis System")
    print("="*60)
    print(f"  Input CSV : {csv_abs}")
    print(f"  Process   : Sequential (Hierarchical via Controller)")
    print(f"  Agents    : Controller → Cleaner → Analyst → Reporter")
    print("="*60 + "\n")

    # Build agents and tasks
    agents = build_agents(csv_abs)
    tasks  = build_tasks(agents, csv_abs)

    # Assemble the Crew
    # memory=False at Crew level — CrewAI's unified memory defaults to gpt-4o-mini
    # and requires OPENAI_API_KEY. Individual agents still have memory=True which
    # keeps context within their own execution. This is the correct setup for
    # Anthropic-only deployments.
    crew = Crew(
        agents=list(agents.values()),
        tasks=tasks,
        process=Process.sequential,
        manager_agent=agents["controller"],
        verbose=True,
        memory=False,
        output_log_file="outputs/crew_run.log",
    )

    # Kick off the crew
    crew_output = crew.kickoff()

    # CrewOutput has .raw (full text) and .tasks_output (list of TaskOutput)
    result_str = crew_output.raw if hasattr(crew_output, "raw") else str(crew_output)

    # ── RL Feedback Scoring ───────────────────────────────────────
    print("\n\n" + "="*60)
    print("  Scoring agent outputs via RL Feedback Loop...")
    print("="*60)

    role_map = {
        0: "data_cleaner",
        1: "statistical_analyst",
        2: "insight_reporter",
        3: "controller"
    }

    task_outputs = crew_output.tasks_output if hasattr(crew_output, "tasks_output") else []
    for i, task_out in enumerate(task_outputs):
        role = role_map.get(i, "unknown")
        output_text = task_out.raw if hasattr(task_out, "raw") else str(task_out)
        entry = score_output(role, output_text)
        s = entry["scores"]
        print(f"  [{role:<22}] composite={s['composite']:.2f} "
              f"(complete={s['completeness']:.2f}, "
              f"specific={s['specificity']:.2f}, "
              f"action={s['actionability']:.2f})")

    print_rl_summary()

    # ── Final output ──────────────────────────────────────────────
    # Always write the final result to disk. output_file on the Task handles
    # the reporter's output; this catches the orchestration summary too.
    report_path = Path("outputs") / "final_report.md"
    if not report_path.exists() or report_path.stat().st_size < 100:
        # File missing or empty — write from crew output
        report_path.write_text(result_str, encoding="utf-8")
        print(f"\n✅ Report written to: {report_path.resolve()}")
    else:
        print(f"\n✅ Final report saved to: {report_path.resolve()}")
        print(f"   Size: {report_path.stat().st_size:,} bytes")

    return result_str
