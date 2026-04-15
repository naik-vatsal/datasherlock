"""
Custom Tool: AnomalyDetectorTool
Purpose: Detect statistical anomalies in numeric CSV columns using Z-score and IQR methods.
Inputs:  CSV file path + column name (or 'all' for all numeric columns)
Outputs: JSON report of flagged rows with anomaly type, value, and severity
"""

import json
import pandas as pd
import numpy as np
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Type


class AnomalyDetectorInput(BaseModel):
    csv_path: str = Field(..., description="Path to the CSV file to analyze")
    column: str = Field(
        default="all",
        description="Column name to analyze, or 'all' for all numeric columns"
    )
    zscore_threshold: float = Field(
        default=2.5,
        description="Z-score threshold for anomaly detection (default 2.5)"
    )


class AnomalyDetectorTool(BaseTool):
    """
    Custom tool that detects statistical anomalies in numeric CSV columns
    using both Z-score and IQR (Interquartile Range) methods.

    This tool enhances the system by catching data quality issues and
    outliers that would otherwise skew analysis results.
    """

    name: str = "anomaly_detector"
    description: str = (
        "Detects statistical anomalies and outliers in numeric CSV columns "
        "using Z-score and IQR methods. Returns flagged rows with severity levels. "
        "Use this to identify data quality issues before analysis."
    )
    args_schema: Type[BaseModel] = AnomalyDetectorInput

    def _run(self, csv_path: str, column: str = "all", zscore_threshold: float = 2.5) -> str:
        """Run Z-score and IQR outlier detection on the specified column(s) and return a JSON report."""
        try:
            df = pd.read_csv(csv_path)
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

            if not numeric_cols:
                return json.dumps({"error": "No numeric columns found in CSV"})

            cols_to_check = numeric_cols if column == "all" else [column]
            cols_to_check = [c for c in cols_to_check if c in numeric_cols]

            if not cols_to_check:
                return json.dumps({"error": f"Column '{column}' not found or not numeric"})

            all_anomalies = []
            summary = {}

            for col in cols_to_check:
                series = df[col].dropna()
                if len(series) < 4:
                    continue

                mean = series.mean()
                std = series.std()
                q1 = series.quantile(0.25)
                q3 = series.quantile(0.75)
                iqr = q3 - q1
                iqr_lower = q1 - 1.5 * iqr
                iqr_upper = q3 + 1.5 * iqr

                col_anomalies = []
                for idx, val in df[col].items():
                    if pd.isna(val):
                        col_anomalies.append({
                            "row": int(idx),
                            "column": col,
                            "value": None,
                            "anomaly_type": "missing_value",
                            "severity": "medium"
                        })
                        continue

                    flags = []
                    zscore = abs((val - mean) / std) if std > 0 else 0

                    if zscore > zscore_threshold:
                        severity = "high" if zscore > zscore_threshold * 1.5 else "medium"
                        flags.append(f"z-score={zscore:.2f}")
                    if val < iqr_lower or val > iqr_upper:
                        flags.append("iqr_outlier")

                    if flags:
                        col_anomalies.append({
                            "row": int(idx),
                            "column": col,
                            "value": round(float(val), 4),
                            "anomaly_type": " + ".join(flags),
                            "severity": "high" if "z-score" in str(flags) and zscore > zscore_threshold * 1.5 else "medium",
                            "mean": round(float(mean), 4),
                            "std": round(float(std), 4)
                        })

                all_anomalies.extend(col_anomalies)
                summary[col] = {
                    "total_anomalies": len(col_anomalies),
                    "missing_values": sum(1 for a in col_anomalies if a["anomaly_type"] == "missing_value"),
                    "outliers": sum(1 for a in col_anomalies if a["anomaly_type"] != "missing_value"),
                    "mean": round(float(mean), 4),
                    "std": round(float(std), 4),
                    "iqr_range": [round(float(iqr_lower), 4), round(float(iqr_upper), 4)]
                }

            result = {
                "total_anomalies_found": len(all_anomalies),
                "columns_analyzed": cols_to_check,
                "summary_by_column": summary,
                "anomalies": all_anomalies[:50]  # cap at 50 for context window
            }
            return json.dumps(result, indent=2)

        except Exception as e:
            return json.dumps({"error": str(e)})
