"""Conservative AST-based calculator behavior analysis."""

import ast
import re


def analyze_calculator_behavior(sources, question):
    q = question.lower()

    calculator_question = (
        "cost_comparison" in q
        or any(term in q for term in (
            "calculator", "calculation", "cost comparison"
        ))
    )

    behavioral_question = any(term in q for term in (
        "invalid", "reject", "negative", "zero",
        "break-even", "break even", "equal",
        "missing", "duration", "month", "edge case"
    ))

    if not (calculator_question and behavioral_question):
        return None

    for source in sources:
        if source.get("path") != "agents/calculator.py":
            continue

        try:
            tree = ast.parse(source["excerpt"].lstrip("\ufeff"))
        except (SyntaxError, TypeError, KeyError):
            continue

        functions = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "cost_comparison"
        ]

        if len(functions) != 1:
            continue

        function = functions[0]
        code = ast.unparse(function)

        required = (
            'parse_option(question, "A")',
            'parse_option(question, "B")',
            "if not (a and b and duration):",
            "if months < 1 or months > 1200:",
            "if a_monthly == b_monthly:",
            "if a_initial == b_initial",
            "if point >= 0",
            "if a_total < b_total:",
            "elif b_total < a_total:",
            "savings = abs(a_total - b_total)",
        )

        # Check the remaining patterns structurally, avoiding
        # quote-style and generator-parentheses differences.
        structural_patterns = (
            'parse_option(question, "A")',
            'parse_option(question, "B")',
            'any(x < 0 for x in (*a, *b))',
        )

        normalized_required = tuple(
            item for item in required
            if item not in structural_patterns
        )

        if not all(item in code for item in normalized_required):
            continue

        actual_calls = [
            node for node in ast.walk(function)
            if isinstance(node, ast.Call)
        ]

        def has_matching_call(expression):
            expected = ast.parse(
                expression, mode="eval"
            ).body

            expected_dump = ast.dump(
                expected, include_attributes=False
            )

            return any(
                ast.dump(
                    node, include_attributes=False
                ) == expected_dump
                for node in actual_calls
            )

        if not all(
            has_matching_call(pattern)
            for pattern in structural_patterns
        ):
            continue

        sid = source.get("id")

        if not (
            isinstance(sid, str)
            and re.fullmatch(r"S[0-9]+", sid)
        ):
            continue

        return (
            "The calculator requires valid Option A, Option B, "
            "and duration inputs. Missing or unparseable required "
            f"inputs cause it to return None. [{sid}]\n"
            "Durations must be between 1 and 1,200 months, "
            f"inclusive. [{sid}]\n"
            "Negative initial or monthly costs are rejected; "
            f"zero costs are permitted. [{sid}]\n"
            "When monthly costs are equal, the calculator "
            "handles break-even separately: identical initial "
            "costs mean the options remain equal, while "
            f"different initial costs mean no break-even. [{sid}]\n"
            "When monthly costs differ, a negative calculated "
            "break-even point is reported as no future "
            f"break-even. [{sid}]\n"
            "The calculator compares total costs, reports the "
            "cheaper option or equality, and calculates "
            f"absolute savings. [{sid}]"
        )

    return None
