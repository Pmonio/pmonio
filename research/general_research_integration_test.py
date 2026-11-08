"""Focused v2.0.2 tests for analyzer JSON and research integration."""

import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(r"C:\Pmonio")
RESEARCH_DIR = ROOT / "research"
sys.path.insert(0, str(RESEARCH_DIR))

from general_analyzer import (  # noqa: E402
    AnalysisResult,
    analyze_source,
    approved_source,
)


def load_workflow():
    spec = importlib.util.spec_from_file_location(
        "pmonio_research_workflow_test", RESEARCH_DIR / "research.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load research workflow")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORKFLOW = load_workflow()


def source_records(question):
    records = []
    for index, item in enumerate(WORKFLOW.function_evidence(question), 1):
        _, path, first, last, excerpt = item
        records.append({
            "id": f"S{index}",
            "path": path,
            "first": first,
            "last": last,
            "excerpt": excerpt,
        })
    return records


class GeneralResearchIntegrationTests(unittest.TestCase):
    def test_json_schema_is_stable_and_serializable(self):
        result = analyze_source(
            "def target(value):\n    if value:\n        return helper(value)\n    return None\n",
            "target",
            "fixture.py",
        )

        self.assertIsInstance(result, AnalysisResult)
        payload = result.to_dict()
        self.assertEqual(
            set(payload),
            {
                "schema_version", "source", "function", "signature",
                "line_range", "parameters", "is_async", "branches",
                "loops", "returns", "calls",
            },
        )
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["line_range"], {"first": 1, "last": 4})
        self.assertEqual(json.loads(result.to_json()), payload)

    def test_cli_text_default_and_json_option(self):
        target = RESEARCH_DIR / "general_analyzer.py"
        text_run = subprocess.run(
            [sys.executable, str(target), "agents/agents.py", "route"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(text_run.returncode, 0)
        self.assertIn("PMONIO GENERALIZED CODE ANALYSIS", text_run.stdout)
        self.assertIn("Execution: NOT PERFORMED", text_run.stdout)

        json_run = subprocess.run(
            [
                sys.executable,
                str(target),
                "--json",
                "agents/agents.py",
                "route",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(json_run.returncode, 0)
        payload = json.loads(json_run.stdout)
        self.assertEqual(payload["function"], "route")
        self.assertEqual(payload["source"], "agents/agents.py")
        self.assertTrue(all(isinstance(item["line"], int) for item in payload["calls"]))

    def test_generalized_analysis_handles_previously_unsupported_function(self):
        sources = source_records("Explain parse_option")
        summary = WORKFLOW.generalized_structural_summary(
            "Explain parse_option", sources
        )

        self.assertIsNotNone(summary)
        self.assertIn("Structural observations (AST only", summary)
        self.assertIn("parse_option", summary)
        self.assertIn("Behavioral inference: None", summary)

        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain parse_option", use_model=True
            )
        self.assertEqual(result, 0)
        self.assertIn("PMONIO VERIFIED STRUCTURAL ANALYSIS", output.getvalue())

    def test_path_qualified_request_resolves_exact_source_and_function(self):
        output = io.StringIO()
        with patch.object(
            WORKFLOW.urllib.request,
            "urlopen",
            side_effect=AssertionError("Ollama must not be called"),
        ):
            with redirect_stdout(output):
                result = WORKFLOW.research(
                    "Explain agents/calculator.py::parse_option",
                    use_model=True,
                )

        text = output.getvalue()
        self.assertEqual(result, 0)
        self.assertIn("agents/calculator.py:7-20", text)
        self.assertIn("def parse_option(question, letter)", text)
        self.assertIn("PMONIO VERIFIED STRUCTURAL ANALYSIS", text)

    def test_research_json_uses_structured_analyzer_schema(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain agents/calculator.py::parse_option",
                use_model=True,
                json_output=True,
            )

        self.assertEqual(result, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["analysis_type"], "verified_structural")
        self.assertEqual(payload["function"], "parse_option")
        self.assertEqual(payload["source"]["path"], "agents/calculator.py")
        self.assertEqual(payload["source"]["id"], "S1")
        self.assertEqual(payload["classification"]["structural_facts"], "verified")
        self.assertIsNone(payload["classification"]["behavioral_inference"])
        self.assertEqual(payload["evidence"]["function"], "parse_option")
        self.assertIn("branches", payload["evidence"])

    def test_qualified_invalid_requests_return_predictable_errors(self):
        references = (
            "agents/calculator.py::missing",
            "agents/calculator.py::",
            "../agents/agents.py::route",
            r"C:\Pmonio\agents\agents.py::route",
            "research/research.py::research",
        )

        for reference in references:
            with self.subTest(reference=reference):
                output = io.StringIO()
                with redirect_stdout(output):
                    result = WORKFLOW.research(
                        f"Explain {reference}", use_model=True
                    )
                self.assertEqual(result, 1)
                self.assertTrue(output.getvalue().startswith("REFUSED:"))

        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain ../agents/agents.py::route",
                use_model=True,
                json_output=True,
            )
        self.assertEqual(result, 1)
        error_payload = json.loads(output.getvalue())
        self.assertEqual(error_payload["status"], "error")
        self.assertEqual(error_payload["error"]["type"], "ValueError")

    def test_qualified_specialized_analysis_keeps_priority(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain agents/calculator.py::cost_comparison invalid duration",
                use_model=True,
            )

        text = output.getvalue()
        self.assertEqual(result, 0)
        self.assertIn("PMONIO VERIFIED CALCULATOR BEHAVIOR", text)
        self.assertNotIn("PMONIO VERIFIED STRUCTURAL ANALYSIS", text)

    def test_no_model_behavior_remains_evidence_only(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain parse_option", use_model=False
            )

        text = output.getvalue()
        self.assertEqual(result, 0)
        self.assertIn("RETRIEVED EVIDENCE", text)
        self.assertNotIn("VERIFIED STRUCTURAL ANALYSIS", text)

    def test_specialized_analysis_precedes_generalized_analysis(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain calculator invalid duration", use_model=True
            )

        text = output.getvalue()
        self.assertEqual(result, 0)
        self.assertIn("PMONIO VERIFIED CALCULATOR BEHAVIOR", text)
        self.assertNotIn("PMONIO VERIFIED STRUCTURAL ANALYSIS", text)

    def test_unsupported_and_ambiguous_requests_remain_unhandled(self):
        self.assertIsNone(
            WORKFLOW.generalized_structural_summary(
                "Explain unknown_function", []
            )
        )

        ambiguous_sources = source_records("Explain main")
        self.assertGreater(len(ambiguous_sources), 1)
        self.assertIsNone(
            WORKFLOW.generalized_structural_summary(
                "Explain main", ambiguous_sources
            )
        )

    def test_restrictions_and_source_execution_are_preserved(self):
        with self.assertRaises(ValueError):
            approved_source("research/research.py")

        result = analyze_source(
            "raise RuntimeError('must not execute')\n"
            "def safe():\n"
            "    return 1\n",
            "safe",
            "no-execution-fixture.py",
        )
        self.assertEqual(result.function, "safe")


if __name__ == "__main__":
    unittest.main()
