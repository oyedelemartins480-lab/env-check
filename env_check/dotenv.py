"""Read .env files. Values are only ever used to tell 'empty' from 'set'."""
from __future__ import annotations

import re
from pathlib import Path

_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_]\w*)\s*=\s*(.*?)\s*$")


def parse(path: Path) -> tuple[dict[str, str], list[str]]:
    """Return (values, duplicate names)."""
    values: dict[str, str] = {}
    duplicates = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.lstrip().startswith("#") or not (m := _LINE.match(line)):
            continue
        key, raw = m.groups()
        if raw[:1] in "\"'" and raw[:1] and (end := raw.find(raw[0], 1)) > 0:
            value = raw[1:end]
        else:
            value = re.split(r"\s+#|^#", raw)[0].strip()
        if key in values:
            duplicates.append(key)
        values[key] = value
    return values, duplicates
