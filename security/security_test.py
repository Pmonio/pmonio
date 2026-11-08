"""Focused tests for Pmonio Security v1."""
from pathlib import Path
from security import read_file, write_file, execute_command, SecurityError

ROOT = Path(r"C:\Pmonio")
test_file = ROOT / "agents" / "calculator.py"

def expect_denied(operation):
    try:
        operation()
    except SecurityError:
        return
    raise AssertionError("Expected operation to be denied")

content = read_file(test_file)
assert "cost_comparison" in content

expect_denied(lambda: read_file(
    Path.home() / "outside-pmonio-test.txt"
))

expect_denied(lambda: write_file(
    ROOT / "security" / "unauthorized.txt",
    "test",
    approved=False,
))

expect_denied(lambda: write_file(
    ROOT / "security" / "unauthorized.txt",
    "test",
    approved=True,
))

expect_denied(lambda: execute_command(
    "echo test",
    approved=True,
))

print("Security v1 focused tests: PASS")


