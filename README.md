# DataSherlock — Multi-Agent Data Analysis System

## What This System Does

DataSherlock takes any CSV file and runs it through a pipeline of four specialized AI agents — a Data Cleaner, a Statistical Analyst, an Insight Reporter, and a Controller that coordinates them all. Each agent uses purpose-built tools to inspect the data, detect outliers, compute statistics, and write a structured business report saved to `outputs/final_report.md`. A built-in RL feedback loop scores every agent's output after each run and injects targeted hints into future prompts to improve quality over time.

---

A CrewAI-powered multi-agent system that analyzes CSV datasets through a coordinated pipeline of specialized AI agents. Built for the **Building Agentic Systems** assignment.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Controller Agent                        │
│         (Orchestrates workflow, delegates tasks)          │
└────────────┬──────────────┬──────────────┬───────────────┘
             │              │              │
             ▼              ▼              ▼
    ┌──────────────┐ ┌──────────────┐ ┌──────────────┐
    │ Data Cleaner │ │  Statistical │ │   Insight    │
    │    Agent     │ │   Analyst    │ │   Reporter   │
    │              │ │    Agent     │ │    Agent     │
    └──────┬───────┘ └──────┬───────┘ └──────┬───────┘
           │                │                │
           ▼                ▼                ▼
    ┌──────────────────────────────────────────────┐
    │                    Tools                      │
    │  CSVSearchTool │ FileReadTool │ FileWriterTool│
    │           AnomalyDetectorTool (custom)        │
    └──────────────────────────────────────────────┘
           │
           ▼
    ┌──────────────────────┐
    │  RL Feedback Loop    │
    │  (scores outputs,    │
    │  adjusts future runs)│
    └──────────────────────┘
```

### Agents

| Agent | Role | Tools |
|-------|------|-------|
| **Controller** | Orchestrates all tasks, manages delegation | FileReadTool, FileWriterTool |
| **Data Cleaner** | Identifies data quality issues, missing values, outliers | FileReadTool, CSVSearchTool, AnomalyDetectorTool |
| **Statistical Analyst** | Computes statistics, trends, correlations | FileReadTool, CSVSearchTool |
| **Insight Reporter** | Synthesizes findings into business report | FileWriterTool, FileReadTool |

### Task Flow (Sequential)

```
Task 1: Data Cleaning  →  Task 2: Statistical Analysis  →  Task 3: Report Generation  →  Task 4: Orchestration Summary
```

Each task receives the output of all previous tasks as context.

### Sample Output

A typical `outputs/final_report.md` begins with:

```
# DataSherlock Analysis Report

## Executive Summary
The sales dataset (500 rows × 9 columns) covers Q1–Q4 2024 across four regions.
Overall revenue totalled $2,847,320, with the North region contributing 34% of that figure.
Three anomalies were detected in the `units_sold` column; none materially affect the trends.

## Key Findings
- **Highest-revenue product:** Widget Pro — $1,102,450 (39% of total)
- **Worst return rate:** Widget Lite in the South region — 18.4%
- **Strongest trend:** Revenue grew 22% month-over-month in Q4
```

### Built-in Tools (3)

1. **CSVSearchTool** — Semantic search and querying over CSV files
2. **FileReadTool** — Read any file from disk into agent context
3. **FileWriterTool** — Write agent output to files on disk

### Custom Tool: AnomalyDetectorTool

Located in `src/tools/anomaly_detector.py`.

**Purpose:** Detects statistical anomalies in numeric CSV columns using two complementary methods:
- **Z-score method:** flags values > 2.5 standard deviations from the mean
- **IQR method:** flags values outside 1.5×IQR from Q1/Q3

**Inputs:**
- `csv_path` (str): path to the CSV file
- `column` (str): specific column name, or `"all"` for all numeric columns
- `zscore_threshold` (float): Z-score cutoff (default: 2.5)

**Outputs:** JSON report with:
- Total anomaly count
- Per-column summary (mean, std, IQR bounds)
- Anomaly table (row, column, value, type, severity)

**Limitations:** Works on numeric columns only; caps output at 50 anomalies to respect LLM context windows.

### RL Feedback Loop

Located in `src/rl_feedback.py`.

Each agent's output is scored on 3 dimensions after every run:
- **Completeness (40%):** Did the agent address all required topics?
- **Specificity (30%):** Did the agent include numbers and evidence?
- **Actionability (30%):** Did the agent provide actionable recommendations?

Scores are logged to `outputs/rl_feedback_log.json`. On subsequent runs, agents whose scores were low in any dimension receive targeted prompt hints to improve.

---

## Project Structure

```
datasherlock/
├── main.py                    # Entry point
├── requirements.txt
├── .env                       # Your API keys (not committed)
├── data/
│   └── sales_data.csv         # Sample dataset
├── outputs/
│   ├── final_report.md        # Generated analysis report
│   ├── rl_feedback_log.json   # RL scoring history
│   └── crew_run.log           # Full crew execution log
├── src/
│   ├── agents.py              # Agent definitions
│   ├── tasks.py               # Task definitions
│   ├── crew.py                # Crew assembly and run
│   ├── rl_feedback.py         # RL scoring module
│   └── tools/
│       └── anomaly_detector.py  # Custom tool
└── tests/
    └── test_system.py         # Evaluation test suite
```

---

## Setup & Installation

### Prerequisites
- Python 3.10+ (download from python.org — tick "Add to PATH" during install on Windows)
- An Anthropic API key (get one at console.anthropic.com)

### 1. Extract and enter the project folder

**Windows (Command Prompt or PowerShell):**
```
tar -xzf datasherlock.tar.gz
cd datasherlock
```

### 2. Create virtual environment

**Windows:**
```
python -m venv venv
venv\Scripts\activate
```

**Mac/Linux:**
```bash
python -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```
pip install -r requirements.txt
```

### 4. Configure environment

Copy `.env.example` to `.env`:

**Windows:**
```
copy .env.example .env
```

**Mac/Linux:**
```bash
cp .env.example .env
```

Then open `.env` in any text editor (Notepad is fine) and paste your key:
```
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### 5. Run the system

```
python main.py
```

To analyze your own CSV (Windows):
```
python main.py --csv data\your_file.csv
```

### 6. Run tests

```
python -m pytest tests\ -v
```

---

## Troubleshooting

**`ANTHROPIC_API_KEY not set` error**
You haven't created a `.env` file yet, or the key is missing from it. Copy `.env.example` to `.env` and paste your key on the `ANTHROPIC_API_KEY=` line.

**`venv\Scripts\activate` is not recognized / cannot be loaded**
PowerShell's execution policy is blocking the activation script. Run this once in an elevated PowerShell window, then retry:
```powershell
Set-ExecutionPolicy RemoteSigned
```

**`No module named crewai`**
The virtual environment is not active. Run `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac/Linux) before `pip install` or `python main.py`.

**`charmap codec can't encode character` error**
Windows is using a legacy encoding for file I/O. Add this line to your `.env` file:
```
PYTHONUTF8=1
```

---

## Outputs

After a successful run:

| File | Description |
|------|-------------|
| `outputs/final_report.md` | Full business analysis report in markdown |
| `outputs/rl_feedback_log.json` | Per-run RL scores for all agents |
| `outputs/crew_run.log` | Full verbose execution log |

---

## Evaluation Metrics

The RL feedback system tracks these metrics across runs:

| Metric | Description | Weight |
|--------|-------------|--------|
| Completeness | % of required topics addressed | 40% |
| Specificity | Density of numbers and evidence | 30% |
| Actionability | Presence of actionable recommendations | 30% |

---

## Using Your Own Dataset

The system works with any CSV file. For best results, your CSV should include:
- At least one date/time column
- Numeric columns (sales, revenue, scores, etc.)
- Categorical columns (region, product, category)

Run with: `python main.py --csv your_data.csv`

---

## Running the Tests

```
python -m pytest tests\ -v
```

The suite contains 21 tests covering tool correctness, RL scoring logic, agent configuration, and the task dependency chain. All 21 should pass with no API calls made.
