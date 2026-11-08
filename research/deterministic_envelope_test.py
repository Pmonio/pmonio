"""Focused v2.0.4 tests for deterministic research JSON envelopes."""

import importlib.util
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path


ROOT = Path(r"C:\Pmonio")
RESEARCH_DIR = ROOT / "research"
sys.path.insert(0, str(RESEARCH_DIR))


def load_workflow():
    spec = importlib.util.spec_from_file_location(
        "pmonio_deterministic_envelope_test", RESEARCH_DIR / "research.py"
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load research workflow")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


WORKFLOW = load_workflow()


class DeterministicEnvelopeTests(unittest.TestCase):
    def run_json(self, question):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                question,
                use_model=True,
                json_output=True,
            )
        self.assertEqual(result, 0)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["status"], "ok")
        self.assertIsInstance(payload["answer"], str)
        self.assertTrue(payload["references"])
        self.assertEqual(
            payload["references"],
            payload["evidence"].get("references", payload["references"]),
        )
        for reference in payload["references"]:
            self.assertRegex(reference["id"], r"^S[0-9]+$")
            self.assertEqual(reference["citation"], f"[{reference['id']}]")
            self.assertIn(reference["citation"], payload["answer"])
        return payload

    def test_each_deterministic_analyzer_uses_the_same_envelope(self):
        cases = (
            (
                "What file security restrictions apply to reads?",
                "verified_security",
            ),
            (
                "Explain calculator invalid duration",
                "verified_calculator_behavior",
            ),
            (
                "Explain cost_comparison",
                "verified_calculator",
            ),
            (
                "Explain router tie priority",
                "verified_router_behavior",
            ),
            (
                "Explain router",
                "verified_router",
            ),
            (
                "Explain agents/calculator.py::parse_option",
                "verified_structural",
            ),
        )

        for question, analysis_type in cases:
            with self.subTest(question=question):
                payload = self.run_json(question)
                self.assertEqual(payload["analysis_type"], analysis_type)
                self.assertTrue(payload["classification"]["deterministic"])
                self.assertEqual(
                    payload["classification"]["execution"],
                    "not_performed",
                )

    def test_human_readable_specialized_output_is_preserved(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain calculator invalid duration",
                use_model=True,
            )

        self.assertEqual(result, 0)
        text = output.getvalue()
        self.assertIn("PMONIO VERIFIED CALCULATOR BEHAVIOR", text)
        self.assertIn("[S1]", text)
        self.assertNotIn('"analysis_type"', text)

    def test_json_errors_use_the_same_versioned_envelope(self):
        output = io.StringIO()
        with redirect_stdout(output):
            result = WORKFLOW.research(
                "Explain ../agents/agents.py::route",
                use_model=True,
                json_output=True,
            )

        self.assertEqual(result, 1)
        payload = json.loads(output.getvalue())
        self.assertEqual(payload["schema_version"], 1)
        self.assertEqual(payload["status"], "error")
        self.assertEqual(payload["analysis_type"], "error")
        self.assertEqual(payload["references"], [])


if __name__ == "__main__":
    unittest.main()
