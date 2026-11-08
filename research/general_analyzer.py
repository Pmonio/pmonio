"""Read-only, generalized AST analysis of approved Python functions.

The analyzer parses source text and never imports or executes the inspected
module. File analysis is restricted to the approved source roots.
"""

from __future__ import annotations

import argparse
import ast
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


ROOT = Path(r"C:\Pmonio").resolve()
ALLOWED = frozenset({"agents", "core", "evals"})
MAX_BYTES = 1_000_000
FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass(frozen=True)
class BranchEvidence:
    line: int
    condition: str


@dataclass(frozen=True)
class LoopEvidence:
    line: int
    kind: str


@dataclass(frozen=True)
class CallEvidence:
    line: int
    name: str


@dataclass(frozen=True)
class AnalysisResult:
    """Structured static facts for one uniquely selected module function."""

    source: str
    function: str
    signature: str
    first_line: int
    last_line: int
    parameters: tuple[str, ...]
    is_async: bool
    branches: tuple[BranchEvidence, ...]
    loops: tuple[LoopEvidence, ...]
    returns: tuple[int, ...]
    calls: tuple[CallEvidence, ...]

    def to_dict(self) -> dict[str, object]:
        """Return the stable, JSON-serializable analysis schema."""
        return {
            "schema_version": 1,
            "source": self.source,
            "function": self.function,
            "signature": self.signature,
            "line_range": {
                "first": self.first_line,
                "last": self.last_line,
            },
            "parameters": list(self.parameters),
            "is_async": self.is_async,
            "branches": [
                {
                    "line": item.line,
                    "condition": item.condition,
                }
                for item in self.branches
            ],
            "loops": [
                {
                    "line": item.line,
                    "kind": item.kind,
                }
                for item in self.loops
            ],
            "returns": [
                {"line": line}
                for line in self.returns
            ],
            "calls": [
                {
                    "line": item.line,
                    "name": item.name,
                }
                for item in self.calls
            ],
        }

    def to_json(self) -> str:
        """Return stable JSON without leaking non-serializable AST objects."""
        return json.dumps(
            self.to_dict(),
            ensure_ascii=False,
            sort_keys=True,
        )


def approved_source(relative_path: str | Path) -> Path:
    """Resolve one approved Python source path without following links."""
    candidate = Path(relative_path)

    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError("Absolute and parent-traversal paths denied")

    if (
        len(candidate.parts) < 2
        or candidate.parts[0] not in ALLOWED
        or candidate.suffix.lower() != ".py"
    ):
        raise ValueError("Source path not approved")

    path = ROOT / candidate

    # Check every path component before resolving. This denies symlinked
    # files and directories even when the final target is inside ROOT.
    components = (ROOT,) + tuple(
        ROOT.joinpath(*candidate.parts[:index])
        for index in range(1, len(candidate.parts) + 1)
    )
    if any(part.is_symlink() for part in components):
        raise ValueError("Symbolic links denied")

    resolved = path.resolve(strict=True)

    if not resolved.is_relative_to(ROOT):
        raise ValueError("Resolved path outside project")
    if not resolved.is_file():
        raise ValueError("Not a regular file")
    if resolved.stat().st_size > MAX_BYTES:
        raise ValueError("Source exceeds size limit")

    return resolved


def _function_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Return a source-like signature without including the function body."""
    prefix = "async def" if isinstance(node, ast.AsyncFunctionDef) else "def"
    arguments = ast.unparse(node.args)
    returns = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    return f"{prefix} {node.name}({arguments}){returns}"


def _parameter_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, ...]:
    args = node.args
    positional = args.posonlyargs + args.args
    names = [arg.arg for arg in positional]
    if args.vararg:
        names.append("*" + args.vararg.arg)
    names.extend(arg.arg for arg in args.kwonlyargs)
    if args.kwarg:
        names.append("**" + args.kwarg.arg)
    return tuple(names)


class _FunctionVisitor(ast.NodeVisitor):
    """Collect evidence from one function, excluding nested scopes."""

    def __init__(self, selected: ast.FunctionDef | ast.AsyncFunctionDef):
        self.selected = selected
        self.branches: list[BranchEvidence] = []
        self.loops: list[LoopEvidence] = []
        self.returns: list[int] = []
        self.calls: list[CallEvidence] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        if node is self.selected:
            for statement in node.body:
                self.visit(statement)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        if node is self.selected:
            for statement in node.body:
                self.visit(statement)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        # A lambda is a nested callable scope; do not report its expression.
        return

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        # Methods and class-level executable statements are separate scopes.
        return

    def visit_If(self, node: ast.If) -> None:
        self.branches.append(
            BranchEvidence(node.lineno, ast.unparse(node.test))
        )
        self.generic_visit(node)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self.branches.append(
            BranchEvidence(node.lineno, ast.unparse(node.test))
        )
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self.loops.append(LoopEvidence(node.lineno, "while"))
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self.loops.append(LoopEvidence(node.lineno, "for"))
        self.generic_visit(node)

    def visit_AsyncFor(self, node: ast.AsyncFor) -> None:
        self.loops.append(LoopEvidence(node.lineno, "async for"))
        self.generic_visit(node)

    def visit_comprehension(self, node: ast.comprehension) -> None:
        kind = "async comprehension for" if node.is_async else "comprehension for"
        line = getattr(node.iter, "lineno", None)
        if line is None:
            line = getattr(node.target, "lineno", self.selected.lineno)
        self.loops.append(LoopEvidence(line, kind))
        self.generic_visit(node)

    def visit_Return(self, node: ast.Return) -> None:
        self.returns.append(node.lineno)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        self.calls.append(CallEvidence(node.lineno, ast.unparse(node.func)))
        self.generic_visit(node)


def _select_function(
    tree: ast.Module, function_name: str
) -> ast.FunctionDef | ast.AsyncFunctionDef:
    matches = [
        node
        for node in tree.body
        if isinstance(node, FUNCTION_NODES) and node.name == function_name
    ]
    if len(matches) != 1:
        raise ValueError("Function not found uniquely at module level")
    return matches[0]


def analyze_source(
    source: str, function_name: str, source_name: str = "<memory>"
) -> AnalysisResult:
    """Analyze source text using AST parsing only."""
    if not isinstance(source, str):
        raise TypeError("Source must be text")
    if not isinstance(function_name, str) or not function_name.isidentifier():
        raise ValueError("Function name must be a valid identifier")

    tree = ast.parse(source, filename=source_name)
    function = _select_function(tree, function_name)
    visitor = _FunctionVisitor(function)
    visitor.visit(function)

    return AnalysisResult(
        source=source_name,
        function=function.name,
        signature=_function_signature(function),
        first_line=function.lineno,
        last_line=function.end_lineno or function.lineno,
        parameters=_parameter_names(function),
        is_async=isinstance(function, ast.AsyncFunctionDef),
        branches=tuple(visitor.branches),
        loops=tuple(visitor.loops),
        returns=tuple(visitor.returns),
        calls=tuple(visitor.calls),
    )


def analyze(relative_path: str | Path, function_name: str) -> AnalysisResult:
    """Analyze a function from an approved file without importing it."""
    path = approved_source(relative_path)
    source = path.read_text(encoding="utf-8-sig")
    return analyze_source(source, function_name, str(relative_path))


def _print_items(items: Iterable[object], formatter) -> None:
    for item in items:
        print("  " + formatter(item))


def print_report(result: AnalysisResult) -> None:
    print("PMONIO GENERALIZED CODE ANALYSIS")
    print(f"Source: {result.source}:{result.first_line}-{result.last_line}")
    print(f"Function: {result.function}")
    print(f"Signature: {result.signature}")
    print(f"Parameters: {', '.join(result.parameters) or '(none)'}")
    print(f"Async: {result.is_async}")
    print()

    print("BRANCH CONDITIONS")
    _print_items(result.branches, lambda item: f"[L{item.line}] {item.condition}")
    if not result.branches:
        print("  None detected")

    print("\nLOOPS")
    _print_items(result.loops, lambda item: f"[L{item.line}] {item.kind}")
    if not result.loops:
        print("  None detected")

    print("\nRETURN STATEMENTS")
    print("  " + (
        ", ".join(f"L{line}" for line in result.returns)
        if result.returns else "None detected"
    ))

    print("\nFUNCTION CALLS")
    _print_items(result.calls, lambda item: f"[L{item.line}] {item.name}")
    if not result.calls:
        print("  None detected")

    print("\nExecution: NOT PERFORMED")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("function")
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Emit the structured analysis as JSON",
    )
    args = parser.parse_args()

    try:
        result = analyze(args.source, args.function)
    except (ValueError, OSError, SyntaxError, TypeError, UnicodeError) as exc:
        print(f"REFUSED: {type(exc).__name__}: {exc}")
        return 1

    if args.json_output:
        print(result.to_json())
    else:
        print_report(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
