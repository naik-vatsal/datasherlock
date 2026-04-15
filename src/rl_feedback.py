"""
RL Feedback Loop Module
-----------------------
Implements a lightweight reinforcement learning-style feedback mechanism
that scores agent outputs and adjusts prompting behavior over time.

Score dimensions:
  - completeness : did the agent address all required points?
  - specificity  : did the agent include numbers/evidence?
  - actionability: did the agent provide actionable recommendations?

Scores are stored in a JSON log and used to weight future agent prompts.
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path


FEEDBACK_LOG = Path(__file__).parent.parent / "outputs" / "rl_feedback_log.json"


def _load_log() -> list:
    """Load and return the RL feedback log from disk, or an empty list if it doesn't exist."""
    if FEEDBACK_LOG.exists():
        with open(FEEDBACK_LOG) as f:
            return json.load(f)
    return []


def _save_log(log: list):
    """Persist the RL feedback log list to disk as JSON, creating the outputs directory if needed."""
    FEEDBACK_LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(FEEDBACK_LOG, "w") as f:
        json.dump(log, f, indent=2)


def score_output(agent_role: str, output: str) -> dict:
    """
    Heuristic scoring of agent output across three dimensions.
    Returns a score dict and saves to the RL feedback log.
    """
    text = output.lower()

    # Completeness: checks for expected section keywords per role
    role_keywords = {
        "data_cleaner": ["missing", "outlier", "null", "dtype", "clean"],
        "statistical_analyst": ["mean", "median", "correlation", "trend", "distribution"],
        "insight_reporter": ["recommend", "finding", "insight", "summary", "conclusion"],
        "controller": ["task", "delegate", "assign", "complete", "workflow"]
    }
    keywords = role_keywords.get(agent_role, ["analysis", "result", "data"])
    completeness = round(sum(1 for k in keywords if k in text) / len(keywords), 2)

    # Specificity: presence of numbers, percentages, statistics
    number_matches = len(re.findall(r'\b\d+\.?\d*\b', output))
    specificity = min(round(number_matches / 20, 2), 1.0)  # cap at 1.0

    # Actionability: action-oriented language
    action_words = ["recommend", "should", "suggest", "consider", "improve",
                    "increase", "decrease", "optimize", "focus", "investigate"]
    actionability = round(min(sum(1 for w in action_words if w in text) / 4, 1.0), 2)

    composite = round((completeness * 0.4 + specificity * 0.3 + actionability * 0.3), 2)

    entry = {
        "timestamp": datetime.now().isoformat(),
        "agent": agent_role,
        "scores": {
            "completeness": completeness,
            "specificity": specificity,
            "actionability": actionability,
            "composite": composite
        },
        "output_length": len(output),
        "output_preview": output[:200]
    }

    log = _load_log()
    log.append(entry)
    _save_log(log)

    return entry


def get_improvement_hint(agent_role: str) -> str:
    """
    Reads past RL scores for this agent and returns a prompt hint
    to steer the agent toward weaker dimensions.
    """
    log = _load_log()
    agent_entries = [e for e in log if e["agent"] == agent_role]

    if not agent_entries:
        return ""  # no history yet

    # Average last 3 runs
    recent = agent_entries[-3:]
    avg_scores = {
        dim: round(sum(e["scores"][dim] for e in recent) / len(recent), 2)
        for dim in ["completeness", "specificity", "actionability"]
    }

    hints = []
    if avg_scores["completeness"] < 0.6:
        hints.append("Make sure to address ALL required analysis points thoroughly.")
    if avg_scores["specificity"] < 0.5:
        hints.append("Include specific numbers, percentages, and statistics in your response.")
    if avg_scores["actionability"] < 0.5:
        hints.append("Provide clear, actionable recommendations based on your findings.")

    if hints:
        return "\n[RL FEEDBACK - Based on past performance, focus on: " + " ".join(hints) + "]"
    return ""


def print_rl_summary():
    """Print a summary table of all RL feedback scores."""
    log = _load_log()
    if not log:
        print("No RL feedback recorded yet.")
        return

    print("\n" + "="*60)
    print("RL FEEDBACK SUMMARY")
    print("="*60)
    for entry in log:
        s = entry["scores"]
        print(f"[{entry['timestamp'][:19]}] {entry['agent']:<22} "
              f"complete={s['completeness']:.2f} "
              f"specific={s['specificity']:.2f} "
              f"action={s['actionability']:.2f} "
              f"→ composite={s['composite']:.2f}")
    print("="*60)
