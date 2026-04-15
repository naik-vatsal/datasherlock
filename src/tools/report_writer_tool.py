"""
Tool: ReportWriterTool
Purpose: Write the final analysis report to disk reliably.
         Replaces FileWriterTool which fails on large reports because
         CrewAI truncates the content argument when it exceeds token limits.

This tool takes the full report content as a single string argument
and writes it directly to outputs/final_report.md using Python file I/O.
"""

from pathlib import Path
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type


class ReportWriterInput(BaseModel):
    content: str = Field(
        ...,
        description="The complete markdown report content to write to disk"
    )
    filename: str = Field(
        default="final_report.md",
        description="Output filename (default: final_report.md)"
    )


class ReportWriterTool(BaseTool):
    """
    Writes the final analysis report to outputs/final_report.md.
    Use this instead of FileWriterTool — it handles large reports reliably.
    Pass the complete report markdown as the 'content' argument.
    """

    name: str = "report_writer"
    description: str = (
        "Write the complete markdown report to disk. "
        "Pass the FULL report text as 'content'. "
        "The file is saved to outputs/final_report.md automatically. "
        "Always include the complete report in the content field — do not split it."
    )
    args_schema: Type[BaseModel] = ReportWriterInput

    def _run(self, content: str, filename: str = "final_report.md") -> str:
        try:
            output_dir = Path("outputs")
            output_dir.mkdir(exist_ok=True)
            output_path = output_dir / filename
            output_path.write_text(content, encoding="utf-8")
            return f"✅ Report successfully written to {output_path.resolve()} ({len(content):,} characters)"
        except Exception as e:
            return f"❌ Failed to write report: {str(e)}"
