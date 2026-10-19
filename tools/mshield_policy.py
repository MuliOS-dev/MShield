#!/usr/bin/env python3
"""Parser and validator for MShield's small policy format."""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

SCOPE_NAMES = {0: "off", 1: "descendants", 2: "capability-only", 3: "deny-all"}
SUPPORTED_KEYS = {"ptrace_scope"}

class PolicyError(ValueError):
    pass

def parse_policy(path: str | Path) -> dict[str, int]:
    policy_path = Path(path)
    try:
        content = policy_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise PolicyError(f"cannot read {policy_path}: {exc}") from exc
    values: dict[str, int] = {}
    for line_number, original in enumerate(content.splitlines(), 1):
        line = original.split("#", 1)[0].strip()
        if not line:
            continue
        if "=" not in line:
            raise PolicyError(f"{policy_path}:{line_number}: expected key=value")
        key, raw = (part.strip() for part in line.split("=", 1))
        if not key or not raw:
            raise PolicyError(f"{policy_path}:{line_number}: empty key or value")
        if key not in SUPPORTED_KEYS:
            raise PolicyError(f"{policy_path}:{line_number}: unsupported setting {key!r}")
        if key in values:
            raise PolicyError(f"{policy_path}:{line_number}: duplicate setting {key!r}")
        try:
            value = int(raw, 10)
        except ValueError as exc:
            raise PolicyError(f"{policy_path}:{line_number}: ptrace_scope must be 0..3") from exc
        if value not in SCOPE_NAMES:
            raise PolicyError(f"{policy_path}:{line_number}: ptrace_scope must be 0..3")
        values[key] = value
    missing = SUPPORTED_KEYS - values.keys()
    if missing:
        raise PolicyError(f"{policy_path}: missing setting(s): {', '.join(sorted(missing))}")
    return values

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for command in ("check", "cmdline", "scope"):
        p = sub.add_parser(command)
        p.add_argument("policy", type=Path)
    sub.add_parser("list")
    args = parser.parse_args(argv)
    if args.command == "list":
        for number, name in SCOPE_NAMES.items():
            print(f"{number}: {name}")
        return 0
    try:
        scope = parse_policy(args.policy)["ptrace_scope"]
    except PolicyError as exc:
        print(f"mshield-policy: error: {exc}", file=sys.stderr)
        return 2
    if args.command == "check":
        print(f"OK: {args.policy}: ptrace_scope={scope} ({SCOPE_NAMES[scope]})")
    elif args.command == "cmdline":
        print(f"mshield.ptrace_scope={scope}")
    else:
        print(scope)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
