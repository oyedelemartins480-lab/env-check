"""Command line entry point."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from .dotenv import parse
from .scan import scan


def _tracked_by_git(path: Path) -> bool:
    try:
        return subprocess.run(["git", "ls-files", "--error-unmatch", path.name], cwd=path.parent,
                              capture_output=True).returncode == 0
    except OSError:
        return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="env-check", description="Compare .env, .env.example and your code.")
    ap.add_argument("folder", nargs="?", type=Path, default=Path("."))
    ap.add_argument("--env", default=".env")
    ap.add_argument("--example", default=".env.example")
    ap.add_argument("--write-example", action="store_true", help="add missing names to the example file, without values")
    ap.add_argument("--ci", action="store_true", help="no .env expected; only check the example against the code")
    a = ap.parse_args(argv)
    if not a.folder.is_dir():
        ap.error(f"{a.folder} is not a folder")

    uses = scan(a.folder)
    env_path, example_path = a.folder / a.env, a.folder / a.example
    env, repeated = parse(env_path) if env_path.is_file() else ({}, [])
    example, _ = parse(example_path) if example_path.is_file() else ({}, [])

    errors, notes = [], []
    if not a.ci:
        for name in sorted(set(uses) | set(example)):
            use = uses.get(name)
            if name not in env and not (use and use["optional"]):
                errors.append(f"missing   {name:<24}" + (f"used in {use['where'][0]}" if use else f"listed in {a.example}"))
            elif name in env and not env[name] and use and not use["optional"]:
                errors.append(f"empty     {name:<24}used in {use['where'][0]}")
        errors += [f"repeated  {name:<24}only the last value counts" for name in repeated]
        if env_path.is_file() and _tracked_by_git(env_path):
            errors.append(f"DANGER    {a.env} is committed to git. Remove it and change those secrets")
        if uses:
            notes += [f"unused    {name:<24}set but not found in the code" for name in sorted(set(env) - set(uses) - set(example))]

    undocumented = sorted(set(uses) - set(example))
    if a.write_example and undocumented:
        text = example_path.read_text(encoding="utf-8") if example_path.is_file() else ""
        if text and not text.endswith("\n"):
            text += "\n"
        example_path.write_text(text + "".join(f"{n}=\n" for n in undocumented), encoding="utf-8")
        print(f"Added {len(undocumented)} name(s) to {a.example}\n")
    else:
        (errors if a.ci else notes).extend(
            f"undocumented {n:<21}add it to {a.example}" for n in undocumented)

    for line in errors + notes:
        print(line)
    if errors or notes:
        print()
    print(f"{len(uses)} variable(s) used in code, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
