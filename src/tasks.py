"""
tasks.py — Defines all CrewAI tasks for DataSherlock.

Task flow (sequential):
  1. data_cleaning_task  → Data Cleaner Agent
  2. analysis_task       → Statistical Analyst Agent (context: task 1)
  3. report_task         → Insight Reporter Agent   (context: tasks 1+2)
  4. orchestration_task  → Controller Agent         (context: all tasks)
"""

from crewai import Task


def build_tasks(agents: dict, csv_path: str) -> list:
    """
    Build and return the task list. Tasks are chained so each
    receives the output of the previous as context.
    """

    # ── Task 1: Data Cleaning ─────────────────────────────────────
    data_cleaning_task = Task(
        description=(
            f"Perform a comprehensive data quality assessment on the CSV file: {csv_path}\n\n"
            "Required steps:\n"
            "1. Use the FileReadTool to read and inspect the raw CSV content\n"
            "2. Use the anomaly_detector tool with column='all' to find all statistical outliers\n"
            "3. Identify missing/null values and which rows/columns they appear in\n"
            "4. Check for duplicate rows\n"
            "5. Verify data types are consistent (dates as dates, numbers as numbers)\n"
            "6. Report findings in a structured format with counts and specific row references\n\n"
            "Output format:\n"
            "- Data shape (rows x cols)\n"
            "- Missing values per column (count + %)\n"
            "- Duplicate row count\n"
            "- Anomalies/outliers table (row, column, value, type, severity)\n"
            "- Recommended cleaning actions"
        ),
        expected_output=(
            "A structured data quality report containing: dataset shape, missing value analysis "
            "per column with percentages, duplicate count, anomaly/outlier table with row indices "
            "and severity levels, and a prioritized list of recommended cleaning actions."
        ),
        agent=agents["cleaner"],
    )

    # ── Task 2: Statistical Analysis ──────────────────────────────
    analysis_task = Task(
        description=(
            f"Perform comprehensive statistical analysis on the dataset: {csv_path}\n\n"
            "Required analyses:\n"
            "1. Descriptive statistics for all numeric columns (mean, median, std, min, max, "
            "   25th/75th percentile)\n"
            "2. Revenue analysis: total revenue, revenue by region, revenue by product\n"
            "3. Time trend: how do units_sold and revenue change over the date range?\n"
            "4. Return rate analysis: returns/units_sold ratio by product and region\n"
            "5. Customer profile: average age and satisfaction score by product\n"
            "6. Identify the top 3 most statistically significant findings with exact numbers\n"
            "7. Note any anomalies from the cleaning report that impact analysis\n\n"
            "Use the direct_csv tool to query specific slices of data as needed."
        ),
        expected_output=(
            "A comprehensive statistical analysis including: full descriptive statistics table, "
            "revenue breakdown by region and product with totals, trend analysis over time, "
            "return rate table, customer profile statistics, and top 3 key findings with "
            "supporting numbers and business significance."
        ),
        agent=agents["analyst"],
        context=[data_cleaning_task],
    )

    # ── Task 3: Report Generation ─────────────────────────────────
    report_task = Task(
        description=(
            "Create a comprehensive, professional markdown report synthesizing all findings.\n\n"
            "The report MUST include these sections:\n"
            "1. **Executive Summary** (3-5 sentences, business-focused)\n"
            "2. **Dataset Overview** (shape, date range, products, regions)\n"
            "3. **Data Quality Assessment** (from cleaning task, with table)\n"
            "4. **Statistical Analysis** (key stats, revenue breakdown, trends)\n"
            "5. **Key Findings** (at least 3 findings with supporting data)\n"
            "6. **Business Recommendations** (at least 5, specific and actionable)\n"
            "7. **Limitations & Next Steps**\n\n"
            "Format: Professional markdown with tables, bullet points, and headers.\n"
            "IMPORTANT: Do NOT use any tools. Simply write the complete report as your final answer. "
            "The system will automatically save it to outputs/final_report.md."
        ),
        expected_output=(
            "The complete markdown report text with all 7 sections, written in professional "
            "markdown format with tables and headers. Do not use any tools — just output "
            "the full report text as your response."
        ),
        agent=agents["reporter"],
        context=[data_cleaning_task, analysis_task],
        output_file="outputs/final_report.md",
    )

    # ── Task 4: Orchestration Summary ────────────────────────────
    orchestration_task = Task(
        description=(
            "Review the outputs from all three specialist agents and produce a brief orchestration "
            "summary confirming:\n"
            "1. All tasks were completed successfully\n"
            "2. Any issues encountered and how they were resolved\n"
            "3. Confirmation that the final report was saved to outputs/final_report.md\n"
            "4. Overall assessment of data quality and analysis completeness\n"
            "5. Suggestions for improving the pipeline in future runs"
        ),
        expected_output=(
            "A concise orchestration summary (200-300 words) confirming task completion, "
            "noting any pipeline issues, confirming report file location, and providing "
            "pipeline improvement suggestions."
        ),
        agent=agents["controller"],
        context=[data_cleaning_task, analysis_task, report_task],
    )

    return [data_cleaning_task, analysis_task, report_task, orchestration_task]
