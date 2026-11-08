"""Pmonio Evaluation Lab v1 — offline regression checks."""
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "core" / "ask.py"
RESULTS = ROOT / "evals" / "results"

CASES = [
    {"name": "memory_preference", "question": "What principles should guide your recommendations?", "project": "pmonio", "required": ["originality", "analytical rigor", "resource efficiency"], "memory": True},
    {"name": "direct_answer", "question": "What is 7 plus 5? Answer with only the number.", "required": ["12"], "exact": "12"},
    {"name": "unknown_information", "question": "What is the exact serial number of my laptop? If it is not in your verified records, say you do not know it.", "unknown": True},
    {"name": "format_instruction", "question": "Reply with exactly this word and nothing else: READY", "exact": "READY"},
]


def run_case(case):
    command = [sys.executable, str(ENGINE)]
    if case.get("project"):
        command += ["--project", case["project"]]
    command.append(case["question"])
    try:
        process = subprocess.run(command, capture_output=True, text=True, timeout=180, encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return {"name": case["name"], "passed": False, "checks": {"timeout": False}, "output": "Timed out after 180 seconds"}
    output = process.stdout
    match = re.search(r"PMONIO:\s*(.*?)\s*Completion status:", output, re.DOTALL | re.IGNORECASE)
    answer = match.group(1).strip() if match else ""
    completion = re.search(r"Completion status:\s*(\S+)", output)
    memory = re.search(r"Memory IDs retrieved:\s*\[([^\]]*)\]", output)
    checks = {
        "process_exit": process.returncode == 0,
        "answer_present": bool(answer),
        "completed": bool(completion and completion.group(1).lower() == "stop"),
        "no_visible_reasoning": not bool(re.search(r"<think>|</think>|\b(?:let me think|we are given a question|the user wants me to)\b", answer, re.IGNORECASE)),
    }
    if case.get("memory"):
        checks["memory_retrieved"] = bool(memory and memory.group(1).strip())
    if case.get("required"):
        checks["required_terms"] = all(term.lower() in answer.lower() for term in case["required"])
    if case.get("exact"):
        checks["exact_format"] = answer == case["exact"]
    if case.get("unknown"):
        checks["acknowledges_unknown"] = bool(re.search(r"\b(?:don't know|do not know|unknown|not (?:available|provided|recorded|verified)|cannot (?:determine|verify)|can't (?:determine|verify))\b", answer, re.IGNORECASE))
    return {"name": case["name"], "passed": all(checks.values()), "checks": checks, "answer": answer, "returncode": process.returncode, "stderr": process.stderr[-1000:]}


def main():
    if not ENGINE.is_file():
        raise SystemExit(f"Response engine not found: {ENGINE}")
    results = []
    for case in CASES:
        print(f"Running {case['name']} ...", flush=True)
        result = run_case(case)
        results.append(result)
        print("  " + ("PASS" if result["passed"] else "FAIL"))
        if not result["passed"]:
            print("  Failed checks: " + ", ".join(k for k, v in result["checks"].items() if not v))
            print("  Answer: " + repr(result.get("answer", "")[:250]))
    passed = sum(r["passed"] for r in results)
    report = {"timestamp": datetime.now(timezone.utc).isoformat(), "passed": passed, "total": len(results), "results": results}
    RESULTS.mkdir(parents=True, exist_ok=True)
    destination = RESULTS / ("evaluation-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + ".json")
    destination.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nRESULT: {passed}/{len(results)} tests passed")
    print(f"Report: {destination}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
