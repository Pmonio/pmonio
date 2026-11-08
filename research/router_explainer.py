"""Deterministic explanation of Pmonio's specialist router."""
import ast


def explain_router(sources, roles=None):
    for source in sources:
        if source["path"] != "agents/agents.py":
            continue

        try:
            tree = ast.parse(source["excerpt"].lstrip("\ufeff"))
        except SyntaxError:
            continue

        functions = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "route"
        ]

        if len(functions) != 1:
            continue

        function = functions[0]
        code = ast.unparse(function)

        required = (
            "question.lower()",
            "KEYWORDS.items()",
            "re.search(",
            "max(scores, key=scores.get)",
            "if any(scores.values()) else 'research'",
        )

        if not all(item in code for item in required):
            continue

        # Do not claim to know the available roles from this
        # function alone: their definitions live elsewhere.
        role_description = ""
        if isinstance(roles, dict) and roles:
            if all(
                isinstance(name, str)
                and isinstance(words, (tuple, list))
                and all(isinstance(word, str) for word in words)
                for name, words in roles.items()
            ):
                role_description = (
                    " Configured specialists: "
                    + ", ".join(roles.keys()) + "."
                )

        return (
            "The specialist agent router converts the user's "
            "question to lowercase, counts matching keywords "
            "for each configured specialist, and selects the "
            "specialist with the highest score. If no keywords "
            "match, it defaults to research."
            + role_description
            + f" [{source['id']}]"
        )

    return None
