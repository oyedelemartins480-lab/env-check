"""Find the variables your code asks for."""
from __future__ import annotations

import ast
import os
import re
from collections import defaultdict
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", "venv", ".venv", "env", "__pycache__", "dist", "build", ".next", "site-packages"}
JS_EXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"}
_JS = re.compile(r"""(?:process|import\.meta)\.env(?:\.([A-Za-z_]\w*)|\[\s*["']([A-Za-z_]\w*)["']\s*\])""")
_JS_COMMENT = re.compile(r"^\s*(?://|\*)")

# Provided by the platform or the tool itself, so never expected in .env
BUILT_IN = {"NODE_ENV", "PATH", "HOME", "USER", "PWD", "CI", "TZ", "MODE", "DEV", "PROD", "SSR", "BASE_URL"}


class _PythonVisitor(ast.NodeVisitor):
    """Recognise os.environ["X"], os.environ.get("X"), os.getenv("X") and config("X")."""

    def __init__(self) -> None:
        self.found: list[tuple[str, int, bool]] = []  # name, line, has default

    @staticmethod
    def _text(node: ast.AST | None) -> str | None:
        return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if ast.unparse(node.value) in ("os.environ", "environ") and isinstance(node.ctx, ast.Load):
            if name := self._text(node.slice):
                self.found.append((name, node.lineno, False))
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        func = ast.unparse(node.func)
        if func in ("os.getenv", "getenv", "os.environ.get", "environ.get", "config") and node.args:
            name = self._text(node.args[0])
            if name and name.isidentifier():
                default = len(node.args) > 1 or any(k.arg == "default" for k in node.keywords)
                self.found.append((name, node.lineno, default))
        self.generic_visit(node)


def scan(root: Path) -> dict[str, dict]:
    """Map each variable to where it is used and whether every use has a default."""
    uses: dict[str, dict] = defaultdict(lambda: {"where": [], "optional": True})
    for folder, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            path = Path(folder, name)
            hits: list[tuple[str, int, bool]] = []
            try:
                if path.suffix == ".py":
                    visitor = _PythonVisitor()
                    visitor.visit(ast.parse(path.read_text(encoding="utf-8-sig")))
                    hits = visitor.found
                elif path.suffix in JS_EXT:
                    for i, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
                        if not _JS_COMMENT.match(line):
                            for m in _JS.finditer(line):
                                fallback = re.match(r"\s*(\|\||\?\?)", line[m.end():]) is not None
                                hits.append((m.group(1) or m.group(2), i, fallback))
            except (SyntaxError, UnicodeDecodeError, OSError, ValueError):
                continue
            for var, line, optional in hits:
                if var not in BUILT_IN:
                    uses[var]["where"].append(f"{path.relative_to(root).as_posix()}:{line}")
                    uses[var]["optional"] &= optional
    return dict(uses)
