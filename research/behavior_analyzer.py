"""Conservative, source-grounded router behavior analysis."""

import ast


EXPECTED_ROUTER = """
def route(question):
    q = question.lower()
    scores = {
        role: sum(
            bool(re.search(
                r'(?<!\\w)' + re.escape(word) + r'(?!\\w)', q
            ))
            for word in words
        )
        for role, words in KEYWORDS.items()
    }
    return max(scores, key=scores.get) if any(scores.values()) else 'research'
"""


def analyze_router_behavior(sources, question):
    q = question.lower()

    if not any(term in q for term in (
        "router", "routing", "route", "tie", "fallback"
    )):
        return None

    router_source = None
    keyword_source = None

    for source in sources:
        if source.get("path") != "agents/agents.py":
            continue

        try:
            tree = ast.parse(source["excerpt"].lstrip("\ufeff"))
        except (SyntaxError, TypeError, KeyError):
            continue

        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name == "route":
                expected = ast.parse(EXPECTED_ROUTER).body[0]

                if ast.dump(node, include_attributes=False) == ast.dump(
                    expected, include_attributes=False
                ):
                    router_source = source

            if isinstance(node, ast.Assign):
                if any(
                    isinstance(target, ast.Name)
                    and target.id == "KEYWORDS"
                    for target in node.targets
                ):
                    try:
                        candidate = ast.literal_eval(node.value)
                    except (ValueError, TypeError, SyntaxError):
                        continue

                    if (
                        isinstance(candidate, dict)
                        and candidate
                        and all(
                            isinstance(role, str)
                            and isinstance(words, (list, tuple))
                            and all(isinstance(word, str) for word in words)
                            for role, words in candidate.items()
                        )
                    ):
                        keyword_source = (source, candidate)

    if router_source is None or keyword_source is None:
        return None

    role_source, roles = keyword_source
    router_id = router_source["id"]
    roles_id = role_source["id"]

    if not all(
        isinstance(sid, str) and sid.startswith("S")
        and sid[1:].isdigit()
        for sid in (router_id, roles_id)
    ):
        return None

    order = list(roles)

    return (
        "Pmonio assigns each specialist a score based on matching "
        "keywords in the lowercased question. "
        f"[{router_id}]\n"
        "When two or more specialists share the highest positive "
        "score, max() selects the first encountered specialist. "
        f"[{router_id}]\n"
        "The current configuration order is: "
        + " -> ".join(order)
        + f". [{roles_id}]\n"
        "If every specialist scores zero, the router selects "
        f"research. [{router_id}]\n"
        "This describes the verified implementation, not an "
        "independently configured tie-breaking policy."
    )
