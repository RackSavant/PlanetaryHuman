"""Local linter for the deterministic Python-subset flight VM.

Usage: python3 tools/lint_vm.py <file.py> <entrypoint>   e.g.
       python3 tools/lint_vm.py flight_sw/ascent_v1.py step

Checks (per FLIGHT_VM_SPEC §1):
  - source <= 24,576 bytes
  - only `import math` allowed
  - banned: is/is-not, lambda, class, try/except/finally, with,
    global/nonlocal, del, assert, yield, await/async, augmented //= %= **=
  - entry point exists: def step(telem, mem) / def step_site(telem, mem)
  - direct recursion in entry function
Prints OK or error list; exit 0/1.
"""

import ast
import sys

MAX_SOURCE_BYTES = 24_576
BANNED_NODES = (
    ast.Lambda,
    ast.ClassDef,
    ast.Try,
    ast.TryStar,
    ast.With,
    ast.AsyncWith,
    ast.AsyncFunctionDef,
    ast.Global,
    ast.Nonlocal,
    ast.Delete,
    ast.Assert,
    ast.Yield,
    ast.YieldFrom,
    ast.Await,
    ast.ImportFrom,
)
BANNED_AUG_OPS = (ast.FloorDiv, ast.Mod, ast.Pow)


def lint(path: str, entry: str) -> list[str]:
    errors = []
    src = open(path, "rb").read()
    if len(src) > MAX_SOURCE_BYTES:
        errors.append(f"source {len(src)}B > {MAX_SOURCE_BYTES}B cap")
    tree = ast.parse(src, filename=path)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name != "math":
                    errors.append(f"line {node.lineno}: import {a.name} not allowed")
        elif isinstance(node, BANNED_NODES):
            errors.append(
                f"line {getattr(node, 'lineno', '?')}: "
                f"{type(node).__name__} not supported"
            )
        elif isinstance(node, ast.Compare):
            if any(isinstance(op, (ast.Is, ast.IsNot)) for op in node.ops):
                errors.append(f"line {node.lineno}: 'is' not supported — use ==")
        elif isinstance(node, ast.AugAssign):
            if isinstance(node.op, BANNED_AUG_OPS):
                errors.append(
                    f"line {node.lineno}: augmented op "
                    f"{type(node.op).__name__}= not supported"
                )

    funcs = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    if entry not in funcs:
        errors.append(f"missing entry point: def {entry}(telem, mem)")
    else:
        fn = funcs[entry]
        args = [a.arg for a in fn.args.args]
        if args[:2] != ["telem", "mem"]:
            errors.append(f"{entry} signature must be ({entry}(telem, mem))")
        for node in ast.walk(fn):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == entry
            ):
                errors.append(f"line {node.lineno}: direct recursion in {entry}")
                break
    return errors


if __name__ == "__main__":
    path, entry = sys.argv[1], sys.argv[2]
    errs = lint(path, entry)
    if errs:
        print("\n".join(f"ERROR: {e}" for e in errs))
        sys.exit(1)
    print("OK")
