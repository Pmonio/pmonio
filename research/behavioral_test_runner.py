"""Pmonio v1.9: fixed-input calculator behavioral tests."""

import importlib.util
import sys
from pathlib import Path

ROOT = Path(r"C:\Pmonio")
CALCULATOR = ROOT / "agents" / "calculator.py"
GENERATOR = ROOT / "research" / "behavioral_tests.py"


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load approved module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def question(a_initial, a_monthly, b_initial, b_monthly, months):
    return (
        f"Option A costs ${a_initial} initially and "
        f"${a_monthly} monthly. "
        f"Option B costs ${b_initial} initially and "
        f"${b_monthly} monthly. "
        f"after {months} months"
    )


BASE = question(100, 20, 200, 10, 12)

CASES = (
    ("missing_options", "after 12 months", None),
    (
        "missing_duration",
        BASE.replace("after 12 months", ""),
        None,
    ),
    ("zero_months", question(100, 20, 200, 10, 0), None),
    ("minimum_months", question(100, 20, 200, 10, 1),
     "Option A after 1 months: $120"),
    ("maximum_months", question(100, 20, 200, 10, 1200),
     "Option A after 1200 months: $24100"),
    ("excessive_months", question(100, 20, 200, 10, 1201), None),
    ("negative_cost", question(-100, 20, 200, 10, 12), None),
    ("zero_cost", question(0, 0, 0, 0, 12),
     "Savings: $0"),
    ("equal_monthly", question(100, 20, 200, 20, 12),
     "No break-even point (equal monthly costs)"),
    ("identical_options", question(100, 20, 100, 20, 12),
     "Break-even: Always equal"),
    ("future_break_even", question(100, 20, 200, 10, 12),
     "Break-even: 10"),
    ("past_break_even", question(200, 20, 100, 10, 12),
     "No future break-even point"),
    ("option_a_cheaper", question(100, 10, 200, 20, 12),
     "Cheaper option: Option A"),
    ("option_b_cheaper", question(200, 20, 100, 10, 12),
     "Cheaper option: Option B"),
    ("equal_totals", question(100, 20, 200, 10, 10),
     "Cheaper option: Both options cost the same"),
)


def run():
    if not CALCULATOR.is_file() or not GENERATOR.is_file():
        print("REFUSED: Approved source file missing.")
        return 2

    # The source recognizer is loaded before the calculator.
    verifier = load_module("pmonio_test_verifier", GENERATOR)

    if not verifier.verify_calculator_source():
        print("REFUSED: Calculator source recognition failed.")
        return 2

    expected_names = tuple(case[0] for case in verifier.CASES)
    actual_names = tuple(case[0] for case in CASES)

    if expected_names != actual_names:
        print("REFUSED: Test proposals and runner disagree.")
        return 2

    calculator = load_module("pmonio_test_calculator", CALCULATOR)

    print("PMONIO CONTROLLED BEHAVIORAL TESTS")
    print("Target: agents/calculator.py::cost_comparison")
    print("Source recognition: PASS")
    print("Execution: FIXED ALLOWLISTED TEST CASES")
    print()

    passed = 0

    for name, input_text, expected in CASES:
        try:
            actual = calculator.cost_comparison(input_text)

            if expected is None:
                success = actual is None
            else:
                success = (
                    isinstance(actual, str)
                    and expected in actual
                )

            if success:
                passed += 1
                print(f"PASS: {name}")
            else:
                print(f"FAIL: {name}")
                print(f"  Expected: {expected!r}")
                print(f"  Actual: {actual!r}")

        except Exception as exc:
            print(f"FAIL: {name}")
            print(f"  Exception: {type(exc).__name__}: {exc}")

    print()
    print(f"RESULT: {passed}/{len(CASES)} passed")
    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(run())
