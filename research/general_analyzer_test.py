"""Focused tests for the read-only generalized AST analyzer."""

import sys
import unittest


sys.path.insert(0, r"C:\Pmonio\research")

from general_analyzer import (  # noqa: E402
    AnalysisResult,
    analyze,
    analyze_source,
    approved_source,
)


class GeneralAnalyzerTests(unittest.TestCase):
    def test_target_functions_are_analyzed_without_execution(self):
        cases = (
            ("agents/calculator.py", "cost_comparison", False),
            ("agents/agents.py", "route", False),
            ("agents/agents.py", "relevant_memories", False),
        )

        for path, name, is_async in cases:
            with self.subTest(path=path, name=name):
                result = analyze(path, name)
                self.assertIsInstance(result, AnalysisResult)
                self.assertEqual(result.function, name)
                self.assertEqual(result.source, path)
                self.assertEqual(result.is_async, is_async)
                self.assertGreaterEqual(result.first_line, 1)
                self.assertGreaterEqual(result.last_line, result.first_line)

    def test_structural_evidence_has_line_numbers(self):
        result = analyze("agents/calculator.py", "cost_comparison")

        self.assertIn("question", result.parameters)
        self.assertTrue(result.signature.startswith("def cost_comparison("))
        self.assertTrue(result.branches)
        self.assertTrue(result.returns)
        self.assertTrue(result.calls)
        self.assertTrue(all(item.line >= result.first_line for item in result.branches))
        self.assertTrue(all(item.line >= result.first_line for item in result.calls))

    def test_expression_branches_and_comprehension_loops_are_reported(self):
        result = analyze("agents/agents.py", "route")

        self.assertEqual(
            [item.condition for item in result.branches],
            ["any(scores.values())"],
        )
        self.assertEqual(
            [item.kind for item in result.loops],
            ["comprehension for", "comprehension for"],
        )

    def test_nested_function_bodies_are_not_attributed(self):
        source = """\
def outer(value):
    if value:
        def nested():
            if hidden():
                return hidden()
        return helper(value)
    return None
"""

        result = analyze_source(source, "outer", "nested-fixture.py")

        self.assertEqual([item.condition for item in result.branches], ["value"])
        self.assertEqual([item.name for item in result.calls], ["helper"])
        self.assertEqual(len(result.returns), 2)

    def test_async_functions_and_async_for_are_supported(self):
        source = """\
async def worker(items):
    async for item in items:
        if item:
            await send(item)
    return item
"""

        result = analyze_source(source, "worker", "async-fixture.py")

        self.assertTrue(result.is_async)
        self.assertEqual(result.parameters, ("items",))
        self.assertEqual([item.kind for item in result.loops], ["async for"])
        self.assertEqual([item.name for item in result.calls], ["send"])

    def test_malformed_source_is_refused(self):
        with self.assertRaises(SyntaxError):
            analyze_source("def broken(:\n    pass\n", "broken")

    def test_disallowed_paths_are_refused(self):
        for path in (
            "research/general_analyzer.py",
            "../agents/agents.py",
            "agents/agents.txt",
            r"C:\Pmonio\agents\agents.py",
        ):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    approved_source(path)

    def test_missing_or_nonunique_module_function_is_refused(self):
        with self.assertRaises(ValueError):
            analyze_source("x = 1\n", "missing")

        duplicate = "def target():\n    return 1\n\ndef target():\n    return 2\n"
        with self.assertRaises(ValueError):
            analyze_source(duplicate, "target")


if __name__ == "__main__":
    unittest.main()
