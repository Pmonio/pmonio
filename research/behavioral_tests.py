"""Pmonio v1.9: deterministic behavioral test proposals."""

import ast
from pathlib import Path


CALCULATOR = Path(r"C:\Pmonio\agents\calculator.py")

CASES = (
    ("missing_options", "Option A or B absent", "None"),
    ("missing_duration", "Duration absent", "None"),
    ("zero_months", "Duration is 0 months", "None"),
    ("minimum_months", "Duration is 1 month", "Accepted"),
    ("maximum_months", "Duration is 1200 months", "Accepted"),
    ("excessive_months", "Duration is 1201 months", "None"),
    ("negative_cost", "An initial or monthly cost is negative", "None"),
    ("zero_cost", "All costs are zero", "Accepted"),
    ("equal_monthly", "Monthly costs match; initial costs differ",
     "No break-even point (equal monthly costs)"),
    ("identical_options", "Initial and monthly costs match",
     "Always equal"),
    ("future_break_even", "Monthly costs differ; crossing is future",
     "Nonnegative break-even"),
    ("past_break_even", "Monthly costs differ; crossing is past",
     "No future break-even point"),
    ("option_a_cheaper", "Option A total is lower", "Option A"),
    ("option_b_cheaper", "Option B total is lower", "Option B"),
    ("equal_totals", "Total costs match", "Both options cost the same"),
)


def verify_calculator_source():
    """Recognize the supported function without executing its source."""
    source = CALCULATOR.read_text(encoding="utf-8-sig")
    tree = ast.parse(source)

    matches = [
        node for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "cost_comparison"
    ]

    if len(matches) != 1:
        return False

    function = matches[0]

    if not isinstance(function, ast.FunctionDef):
        return False

    normalized = ast.unparse(function)

    required = (
        "parse_option(question, 'A')",
        "parse_option(question, 'B')",
        "months < 1 or months > 1200",
        "a_initial + a_monthly * months",
        "b_initial + b_monthly * months",
        "a_monthly == b_monthly",
        "point >= 0",
        "abs(a_total - b_total)",
        "return None",
    )

    return all(item in normalized for item in required)


def generate():
    if not verify_calculator_source():
        print("REFUSED: Calculator implementation not recognized.")
        return 1

    print("PMONIO BEHAVIORAL TEST PROPOSALS")
    print("Target: agents/calculator.py::cost_comparison")
    print("Execution: NOT PERFORMED")
    print("Source recognition: PASS")
    print()

    for index, (name, scenario, expected) in enumerate(CASES, 1):
        print(f"{index:02d}. {name}")
        print(f"    Scenario: {scenario}")
        print(f"    Expected: {expected}")
        print("    Status: NOT RUN")

    print()
    print(f"Generated: {len(CASES)} proposed test scenarios")
    return 0


if __name__ == "__main__":
    raise SystemExit(generate())
