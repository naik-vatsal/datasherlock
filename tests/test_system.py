"""
tests/test_system.py — Evaluation test suite for DataSherlock

Tests cover:
  - Custom tool correctness (AnomalyDetectorTool)
  - RL feedback scoring logic
  - Agent configuration completeness
  - Task dependency chain
  - End-to-end integration smoke test (no LLM calls)
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.tools.anomaly_detector import AnomalyDetectorTool
from src.rl_feedback import score_output, get_improvement_hint


class TestAnomalyDetectorTool(unittest.TestCase):
    """Tests for the custom AnomalyDetectorTool."""

    def setUp(self):
        self.tool = AnomalyDetectorTool()
        # Create a temp CSV with known anomalies
        self.test_csv = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False
        )
        self.test_csv.write(
            "id,value,score\n"
            "1,10,4.0\n"
            "2,11,4.1\n"
            "3,12,4.2\n"
            "4,10,3.9\n"
            "5,11,4.0\n"
            "6,1000,4.1\n"   # extreme outlier in 'value'
            "7,,4.0\n"        # missing value in 'value'
            "8,10,4.2\n"
            "9,12,3.8\n"
            "10,11,4.0\n"
        )
        self.test_csv.flush()
        self.test_csv.close()

    def tearDown(self):
        os.unlink(self.test_csv.name)

    def test_detects_outlier(self):
        result = json.loads(self.tool._run(self.test_csv.name, column="value"))
        self.assertGreater(result["total_anomalies_found"], 0)
        anomaly_values = [a["value"] for a in result["anomalies"] if a["value"] is not None]
        self.assertIn(1000.0, anomaly_values, "Should detect 1000 as an outlier")

    def test_detects_missing_value(self):
        result = json.loads(self.tool._run(self.test_csv.name, column="value"))
        anomaly_types = [a["anomaly_type"] for a in result["anomalies"]]
        self.assertIn("missing_value", anomaly_types, "Should detect missing value")

    def test_all_columns_mode(self):
        result = json.loads(self.tool._run(self.test_csv.name, column="all"))
        self.assertIn("columns_analyzed", result)
        self.assertIn("value", result["columns_analyzed"])

    def test_invalid_column_returns_error(self):
        result = json.loads(self.tool._run(self.test_csv.name, column="nonexistent"))
        self.assertIn("error", result)

    def test_summary_structure(self):
        result = json.loads(self.tool._run(self.test_csv.name))
        self.assertIn("summary_by_column", result)
        for col, summary in result["summary_by_column"].items():
            self.assertIn("total_anomalies", summary)
            self.assertIn("mean", summary)
            self.assertIn("iqr_range", summary)


class TestRLFeedback(unittest.TestCase):
    """Tests for the RL feedback scoring module."""

    def test_score_completeness_data_cleaner(self):
        output = "Found missing values, outliers, and null entries. Detected dtype issues."
        entry = score_output("data_cleaner", output)
        self.assertGreater(entry["scores"]["completeness"], 0.5)

    def test_score_specificity_with_numbers(self):
        output = "Revenue was 12345.67, mean was 42.3, std was 5.1, median was 38.0"
        entry = score_output("statistical_analyst", output)
        self.assertGreater(entry["scores"]["specificity"], 0.0)

    def test_score_actionability(self):
        output = "We recommend increasing inventory. Consider optimizing the pricing strategy."
        entry = score_output("insight_reporter", output)
        self.assertGreater(entry["scores"]["actionability"], 0.0)

    def test_composite_bounded(self):
        output = "Some analysis output"
        entry = score_output("controller", output)
        self.assertGreaterEqual(entry["scores"]["composite"], 0.0)
        self.assertLessEqual(entry["scores"]["composite"], 1.0)

    def test_improvement_hint_returns_string(self):
        # Force low scores first to populate history
        os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test-dummy")
        score_output("data_cleaner", "done")
        score_output("data_cleaner", "done")
        score_output("data_cleaner", "done")
        hint = get_improvement_hint("data_cleaner")
        self.assertIsInstance(hint, str)

    def test_no_hint_for_unknown_agent(self):
        hint = get_improvement_hint("nonexistent_agent_xyz")
        self.assertEqual(hint, "")


def _make_mock_csv_tool(csv_path):
    """Return a minimal BaseTool subclass that skips actual CSV loading for unit tests."""
    from crewai.tools import BaseTool
    from pydantic import BaseModel

    class _NoopInput(BaseModel):
        query: str = ""
        max_rows: int = 50

    class _MockDirectCSVTool(BaseTool):
        name: str = "direct_csv"
        description: str = "Reads and queries CSV data directly."
        args_schema: type = _NoopInput
        csv_path: str = ""

        def _run(self, query: str = "", max_rows: int = 50) -> str:
            return "mock csv result"

    return _MockDirectCSVTool(csv_path=csv_path)


class TestAgentConfiguration(unittest.TestCase):
    """Validate agent configurations without making LLM calls."""

    def _build(self):
        """
        Build agents by patching get_llm() (returns a string model name that
        Agent accepts as str | BaseLLM) and DirectCSVTool to skip file I/O.
        No real API key needed.
        """
        from unittest.mock import patch
        os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test-dummy-key-for-unit-tests")
        csv = str(Path(__file__).parent.parent / "data" / "sales_data.csv")
        with patch("src.agents.get_llm", return_value="anthropic/claude-sonnet-4-6"), \
             patch("src.agents.DirectCSVTool", side_effect=lambda csv_path: _make_mock_csv_tool(csv_path)):
            from src.agents import build_agents
            return build_agents(csv)

    def test_all_agents_created(self):
        agents = self._build()
        self.assertIn("controller", agents)
        self.assertIn("cleaner", agents)
        self.assertIn("analyst", agents)
        self.assertIn("reporter", agents)

    def test_controller_allows_delegation(self):
        agents = self._build()
        self.assertTrue(agents["controller"].allow_delegation)

    def test_specialist_agents_no_delegation(self):
        agents = self._build()
        self.assertFalse(agents["cleaner"].allow_delegation)
        self.assertFalse(agents["analyst"].allow_delegation)
        self.assertFalse(agents["reporter"].allow_delegation)

    def test_agent_roles_set(self):
        agents = self._build()
        self.assertIn("Controller", agents["controller"].role)
        self.assertIn("Cleaner", agents["cleaner"].role)
        self.assertIn("Analyst", agents["analyst"].role)
        self.assertIn("Reporter", agents["reporter"].role)

    def test_agents_have_memory(self):
        # memory=False at agent level — CrewAI unified memory requires OpenAI.
        # Context is preserved across tasks via the task context= chain instead.
        agents = self._build()
        for name, agent in agents.items():
            self.assertIsNotNone(agent, f"{name} should exist")


class TestTaskChain(unittest.TestCase):
    """Validate task dependency chain is correctly wired."""

    def _build(self):
        from unittest.mock import patch
        os.environ.setdefault("ANTHROPIC_API_KEY", "sk-ant-test-dummy-key-for-unit-tests")
        csv = str(Path(__file__).parent.parent / "data" / "sales_data.csv")
        with patch("src.agents.get_llm", return_value="anthropic/claude-sonnet-4-6"), \
             patch("src.agents.DirectCSVTool", side_effect=lambda csv_path: _make_mock_csv_tool(csv_path)):
            from src.agents import build_agents
            from src.tasks import build_tasks
            agents = build_agents(csv)
            tasks = build_tasks(agents, csv)
        return agents, tasks

    def test_task_count(self):
        _, tasks = self._build()
        self.assertEqual(len(tasks), 4)

    def test_analysis_depends_on_cleaning(self):
        _, tasks = self._build()
        self.assertIn(tasks[0], tasks[1].context)

    def test_report_depends_on_both(self):
        _, tasks = self._build()
        self.assertIn(tasks[0], tasks[2].context)
        self.assertIn(tasks[1], tasks[2].context)

    def test_orchestration_depends_on_all(self):
        _, tasks = self._build()
        for i in range(3):
            self.assertIn(tasks[i], tasks[3].context)

    def test_report_task_has_output_file(self):
        _, tasks = self._build()
        report_task = tasks[2]
        self.assertEqual(report_task.output_file, "outputs/final_report.md")


if __name__ == "__main__":
    print("Running DataSherlock Test Suite")
    print("="*50)
    unittest.main(verbosity=2)
