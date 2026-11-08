"""Pmonio v1.9: controlled router behavioral tests."""

import ast
import re
import sys
from pathlib import Path

SOURCE = Path(r"C:\Pmonio\agents\agents.py")

CASES = (
    ("coding_python", "Help me debug Python", "coding"),
    ("coding_api", "Fix this API exception", "coding"),
    ("analytical_cost", "Calculate the cost", "analytical"),
    ("analytical_risk", "Estimate the risk", "analytical"),
    ("creative_brand", "Design a brand logo", "creative"),
    ("creative_story", "Write a creative story", "creative"),
    ("research_evidence", "Research the evidence", "research"),
    ("research_sources", "Verify the sources", "research"),
    ("uppercase", "DEBUG PYTHON", "coding"),
    ("mixed_case", "DeSiGn a LoGo", "creative"),
    ("punctuation", "debug, python!", "coding"),
    ("word_boundary", "coded", "research"),
    ("two_way_tie", "python budget", "coding"),
    ("three_way_tie", "python budget logo", "coding"),
    ("multiple_keywords", "cost budget forecast", "analytical"),
    ("no_keywords", "Hello there", "research"),
    ("empty_question", "", "research"),
    ("repeated_keyword", "python python python", "coding"),
)


def load_verified_router():
    source = SOURCE.read_text(encoding="utf-8-sig")
    tree = ast.parse(source)

    assignments = [
        node for node in tree.body
        if isinstance(node, ast.Assign)
        and len(node.targets) == 1
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "KEYWORDS"
    ]

    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "route"
    ]

    if len(assignments) != 1 or len(functions) != 1:
        raise ValueError("Router structure not recognized")

    keywords = ast.literal_eval(assignments[0].value)

    if not isinstance(keywords, dict):
        raise ValueError("Unexpected keyword configuration")

    if tuple(keywords) != (
        "coding", "analytical", "creative", "research"
    ):
        raise ValueError("Unexpected specialist order")

    if not all(
        isinstance(words, tuple)
        and all(isinstance(word, str) for word in words)
        for words in keywords.values()
    ):
        raise ValueError("Unexpected keyword values")

    function = functions[0]

    expected = (
        "def route(question):\n"
        "    q = question.lower()\n"
        "    scores = {role: sum(bool(re.search("
        "r'(?<!\\w)' + re.escape(word) + r'(?!\\w)', q)) "
        "for word in words) for role, words in KEYWORDS.items()}\n"
        "    return max(scores, key=scores.get) "
        "if any(scores.values()) else 'research'"
    )

    if ast.dump(
        function,
        include_attributes=False
    ) != ast.dump(
        ast.parse(expected).body[0],
        include_attributes=False
    ):
        raise ValueError("Router implementation has changed")

    namespace = {
        "re": re,
        "KEYWORDS": keywords,
    }

    isolated = ast.Module(
        body=[function],
        type_ignores=[],
    )
    ast.fix_missing_locations(isolated)

    exec(
        compile(isolated, "<verified-router>", "exec"),
        {"__builtins__": {"bool": bool, "sum": sum,
                          "max": max, "any": any},
         **namespace},
        namespace,
    )

    return namespace["route"]


def main():
    try:
        route = load_verified_router()
    except Exception as exc:
        print(f"REFUSED: {type(exc).__name__}: {exc}")
        return 2

    print("PMONIO CONTROLLED ROUTER TESTS")
    print("Target: agents/agents.py::route")
    print("Source recognition: PASS")
    print()

    passed = 0

    for name, question, expected in CASES:
        try:
            actual = route(question)
            if actual == expected:
                print(f"PASS: {name}")
                passed += 1
            else:
                print(
                    f"FAIL: {name} "
                    f"(expected={expected}, actual={actual})"
                )
        except Exception as exc:
            print(f"FAIL: {name} ({type(exc).__name__}: {exc})")

    print()
    print(f"RESULT: {passed}/{len(CASES)} passed")

    return 0 if passed == len(CASES) else 1


if __name__ == "__main__":
    sys.exit(main())
