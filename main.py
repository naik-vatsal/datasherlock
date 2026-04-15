#!/usr/bin/env python3
"""
main.py — Entry point for DataSherlock Multi-Agent Data Analysis System

Usage (Windows):
    python main.py
    python main.py --csv data\\sales_data.csv

Usage (Mac/Linux):
    python main.py
    python main.py --csv data/sales_data.csv
"""

import argparse
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Validate Anthropic key
if not os.getenv("ANTHROPIC_API_KEY"):
    print("\n❌  ERROR: ANTHROPIC_API_KEY not set.")
    print("    1. Copy .env.example to .env")
    print("    2. Open .env and paste your key: ANTHROPIC_API_KEY=sk-ant-...")
    print("    3. Get your key at: https://console.anthropic.com/")
    sys.exit(1)

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from src.crew import run_crew


def main():
    parser = argparse.ArgumentParser(
        description="DataSherlock — Multi-Agent CSV Data Analysis System"
    )
    parser.add_argument(
        "--csv",
        default=str(Path("data") / "sales_data.csv"),  # Windows-safe default path
        help="Path to the CSV file to analyze (default: data/sales_data.csv)"
    )
    args = parser.parse_args()

    csv_path = Path(args.csv)
    if not csv_path.exists():
        print(f"\n❌  ERROR: CSV file not found: {csv_path}")
        print(f"    Make sure you are running from the datasherlock\\ folder.")
        sys.exit(1)

    print(f"\n🔍 Analyzing: {csv_path}")
    result = run_crew(str(csv_path))

    print("\n" + "="*60)
    print("  DataSherlock run complete.")
    print(f"  Report   → {Path('outputs') / 'final_report.md'}")
    print(f"  RL log   → {Path('outputs') / 'rl_feedback_log.json'}")
    print(f"  Full log → {Path('outputs') / 'crew_run.log'}")
    print("="*60 + "\n")


if __name__ == "__main__":
    main()
