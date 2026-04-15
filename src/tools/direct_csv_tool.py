"""
Tool: DirectCSVTool
Purpose: Read, filter, and summarise a CSV file directly using pandas.
         Replaces CSVSearchTool (which required OpenAI embeddings) by leveraging
         Claude's large context window to reason over CSV data directly.

Inputs:
  - query   : what to look for (e.g. "show revenue by region", "rows where units_sold > 200")
  - max_rows: max rows to return in the result (default 50, to stay within context limits)

Outputs: A plain-text summary of matching rows or computed stats.
"""

import json
import pandas as pd
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type


class DirectCSVInput(BaseModel):
    query: str = Field(
        ...,
        description=(
            "Natural language query about the CSV. Examples: "
            "'show all columns', 'rows where units_sold > 200', "
            "'group by region and sum revenue', 'describe all numeric columns', "
            "'show first 10 rows', 'count missing values per column'"
        )
    )
    max_rows: int = Field(
        default=50,
        description="Maximum number of rows to return (default 50)"
    )


class DirectCSVTool(BaseTool):
    """
    Reads and queries a CSV file directly using pandas — no vector store or
    embeddings required. Agents can ask for summaries, filters, and aggregations
    in plain English and get back structured results.

    This is Tool 2 in the DataSherlock pipeline (data processing/transformation).
    It replaces CSVSearchTool to avoid the OpenAI embeddings dependency.
    """

    name: str = "direct_csv"
    description: str = (
        "Read, filter, and summarise CSV data directly. "
        "Use for: viewing columns, filtering rows, grouping by category, "
        "computing aggregates (sum/mean/count), describing statistics, "
        "and counting missing values. Pass a plain English query."
    )
    args_schema: Type[BaseModel] = DirectCSVInput
    csv_path: str = ""

    def _run(self, query: str, max_rows: int = 50) -> str:
        """Execute a pandas operation based on the natural language query."""
        try:
            df = pd.read_csv(self.csv_path)
            q = query.lower().strip()

            # ── Dispatch on query keywords ────────────────────────

            # Schema / column info
            if any(k in q for k in ["columns", "schema", "fields", "structure", "show all columns"]):
                info = {
                    "shape": list(df.shape),
                    "columns": list(df.columns),
                    "dtypes": {c: str(t) for c, t in df.dtypes.items()},
                    "sample_row": df.head(1).to_dict(orient="records")
                }
                return json.dumps(info, indent=2)

            # Describe / statistics
            if any(k in q for k in ["describe", "statistics", "stats", "summary"]):
                return df.describe(include="all").to_string()

            # Missing values
            if any(k in q for k in ["missing", "null", "nan", "empty"]):
                missing = df.isnull().sum()
                pct = (df.isnull().mean() * 100).round(2)
                result = pd.DataFrame({"missing_count": missing, "missing_pct": pct})
                result = result[result["missing_count"] > 0]
                if result.empty:
                    return "No missing values found."
                return result.to_string()

            # Duplicates
            if "duplicate" in q:
                n = df.duplicated().sum()
                return f"Duplicate rows: {n}"

            # Head / first N rows
            if any(k in q for k in ["first", "head", "top", "preview"]):
                n = 10
                for word in q.split():
                    if word.isdigit():
                        n = min(int(word), max_rows)
                        break
                return df.head(n).to_string()

            # Group by + aggregation
            if "group" in q or "by region" in q or "by product" in q or "aggregate" in q:
                # Detect groupby column
                group_col = None
                for col in df.columns:
                    if col.lower() in q:
                        group_col = col
                        break
                if group_col is None:
                    # default: group by first object column
                    obj_cols = df.select_dtypes(include="object").columns
                    group_col = obj_cols[0] if len(obj_cols) > 0 else df.columns[0]

                # Detect aggregation
                num_cols = df.select_dtypes(include="number").columns.tolist()
                if "sum" in q:
                    result = df.groupby(group_col)[num_cols].sum()
                elif "mean" in q or "average" in q or "avg" in q:
                    result = df.groupby(group_col)[num_cols].mean().round(2)
                elif "count" in q:
                    result = df.groupby(group_col).size().rename("count")
                else:
                    result = df.groupby(group_col)[num_cols].sum()

                return result.to_string()

            # Filter rows by condition (simple: column > value)
            if any(k in q for k in ["where", "filter", "rows where", "greater", "less", ">"]):
                # Try to find column and threshold
                for col in df.select_dtypes(include="number").columns:
                    if col.lower() in q:
                        for word in q.split():
                            try:
                                threshold = float(word.replace(",", ""))
                                if ">" in q or "greater" in q or "more" in q:
                                    filtered = df[df[col] > threshold]
                                else:
                                    filtered = df[df[col] < threshold]
                                return filtered.head(max_rows).to_string()
                            except ValueError:
                                continue

            # Correlation
            if "correlation" in q or "corr" in q:
                return df.select_dtypes(include="number").corr().round(3).to_string()

            # Value counts for a column
            if "value count" in q or "unique" in q or "distribution" in q:
                for col in df.columns:
                    if col.lower() in q:
                        return df[col].value_counts().head(max_rows).to_string()

            # Fallback: return describe + head
            return (
                f"Dataset shape: {df.shape}\n\n"
                f"Column info:\n{df.dtypes.to_string()}\n\n"
                f"First 5 rows:\n{df.head(5).to_string()}\n\n"
                f"Numeric summary:\n{df.describe().to_string()}"
            )

        except FileNotFoundError:
            return f"Error: CSV file not found at {self.csv_path}"
        except Exception as e:
            return f"Error processing CSV: {str(e)}"
