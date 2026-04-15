"""
agents.py — Defines all CrewAI agents for DataSherlock.

Architecture:
  Controller Agent       → orchestrates the workflow, delegates tasks
  Data Cleaner Agent     → cleans data, handles missing values & types
  Statistical Analyst    → runs statistics, correlations, trend analysis
  Insight Reporter       → synthesizes all findings into a final report

LLM: Claude claude-sonnet-4-6 via Anthropic API (no OpenAI required)
Tools:
  - FileReadTool     (Tool 1: read CSV and any file from disk)
  - DirectCSVTool    (Tool 2: purpose-built CSV reader/querier — replaces CSVSearchTool
                      which required OpenAI embeddings. Claude's large context window
                      makes a vector store unnecessary for typical CSV sizes.)
  - FileWriterTool   (Tool 3: write the final report to disk)
  - AnomalyDetectorTool (Custom: Z-score + IQR statistical outlier detection)
"""

from crewai import Agent, LLM
from crewai_tools import FileReadTool

from src.tools.anomaly_detector import AnomalyDetectorTool
from src.tools.direct_csv_tool import DirectCSVTool
from src.rl_feedback import get_improvement_hint


def get_llm() -> LLM:
    """
    Build and return the Claude LLM instance.
    Extracted into its own function so unit tests can patch
    src.agents.get_llm without triggering Anthropic provider validation.
    """
    return LLM(
        model="anthropic/claude-sonnet-4-6",
        temperature=0.2,
    )


def build_agents(csv_path: str) -> dict:
    """
    Build and return all agents. Uses Claude claude-sonnet-4-6 as the LLM.
    Injects RL feedback hints into goals based on past performance scores.
    """

    # ── LLM ───────────────────────────────────────────────────────
    claude_llm = get_llm()

    # ── Built-in tools ────────────────────────────────────────────
    file_reader   = FileReadTool()                    # Tool 1: read any file from disk
    direct_csv    = DirectCSVTool(csv_path=csv_path)  # Tool 2: query/summarise CSV directly
    # Tool 3 (FileWriterTool) removed — output_file on the report Task handles writing directly

    # ── Custom tool ───────────────────────────────────────────────
    anomaly_detector = AnomalyDetectorTool()          # Custom: Z-score + IQR anomaly detection

    # ── RL hints (empty on first run, populated after) ────────────
    cleaner_hint  = get_improvement_hint("data_cleaner")
    analyst_hint  = get_improvement_hint("statistical_analyst")
    reporter_hint = get_improvement_hint("insight_reporter")

    # ── 1. Controller Agent ───────────────────────────────────────
    controller = Agent(
        role="Data Analysis Controller",
        goal=(
            "Orchestrate the complete data analysis workflow. Delegate the data cleaning task "
            "to the Data Cleaner, the statistical analysis task to the Statistical Analyst, "
            "and the report generation task to the Insight Reporter. Ensure each agent receives "
            "the outputs of the previous stage. Once all tasks are complete, confirm success."
        ),
        backstory=(
            "You are a senior data science lead who has orchestrated hundreds of data analysis "
            "pipelines. You know how to break complex analytical projects into well-defined stages, "
            "assign the right agent to the right task, and synthesize results into executive-ready "
            "deliverables. You are meticulous about data quality and actionable insights."
        ),
        llm=claude_llm,
        tools=[],
        allow_delegation=True,
        verbose=True,
        memory=False,
    )

    # ── 2. Data Cleaner Agent ─────────────────────────────────────
    cleaner = Agent(
        role="Data Cleaner",
        goal=(
            f"Analyze the CSV file at {csv_path} for data quality issues: missing values, "
            "incorrect data types, duplicate rows, and outliers. Use the anomaly_detector tool "
            "to identify statistical outliers. Use the direct_csv tool to inspect specific columns. "
            "Produce a structured data quality report including counts of issues found and specific "
            "recommendations for handling each type."
            + cleaner_hint
        ),
        backstory=(
            "You are a meticulous data engineer with deep expertise in data quality assessment. "
            "You have cleaned datasets ranging from hundreds to millions of rows and know every "
            "common data quality pitfall: silent nulls, type coercion errors, impossible values, "
            "and distribution outliers. You never skip the anomaly check."
        ),
        llm=claude_llm,
        tools=[file_reader, direct_csv, anomaly_detector],
        allow_delegation=False,
        verbose=True,
        memory=False,
    )

    # ── 3. Statistical Analyst Agent ──────────────────────────────
    analyst = Agent(
        role="Statistical Analyst",
        goal=(
            f"Perform deep statistical analysis on the cleaned dataset at {csv_path}. "
            "Use the direct_csv tool to query specific columns and slices. "
            "Calculate: descriptive statistics (mean, median, std, min, max) for all numeric columns, "
            "revenue trends over time, performance by region and product, return rate analysis, "
            "and correlation between numeric variables. Identify the top 3 statistically significant "
            "findings with supporting numbers."
            + analyst_hint
        ),
        backstory=(
            "You are a quantitative analyst with expertise in statistical modeling and business "
            "intelligence. You always lead with numbers and never make claims without evidence. "
            "You know how to spot trends hidden in raw data and translate them into business-relevant "
            "language. Your analyses are always precise, cited, and reproducible."
        ),
        llm=claude_llm,
        tools=[file_reader, direct_csv],
        allow_delegation=False,
        verbose=True,
        memory=False,
    )

    # ── 4. Insight Reporter Agent ─────────────────────────────────
    reporter = Agent(
        role="Insight Reporter",
        goal=(
            "Synthesize the data quality report and statistical analysis into a comprehensive, "
            "structured markdown report. The report must include: an executive summary, key findings "
            "with supporting data, data quality assessment, statistical highlights, and at least 5 "
            "specific actionable business recommendations. "
            "Write the COMPLETE report as your final answer — do not use any tools."
            + reporter_hint
        ),
        backstory=(
            "You are a business intelligence consultant who specializes in translating complex data "
            "analyses into compelling narratives for executive audiences. Your reports are known for "
            "being clear, well-structured, and immediately actionable. You always back every "
            "recommendation with data and never use vague language."
        ),
        llm=claude_llm,
        tools=[],
        allow_delegation=False,
        verbose=True,
        memory=False,
    )

    return {
        "controller": controller,
        "cleaner": cleaner,
        "analyst": analyst,
        "reporter": reporter
    }
