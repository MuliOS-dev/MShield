#!/usr/bin/env python3
"""Integrate MShield into a Linux 7.2.x tree and configure its LSM entry."""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import shutil
import sys

class IntegrationError(RuntimeError):
    pass

def kernel_version(source: Path) -> tuple[int, int, int]:
    makefile = source / "Makefile"
    if not makefile.is_file():
        raise IntegrationError(f"{source} does not look like a Linux kernel source tree")
    text = makefile.read_text(encoding="utf-8", errors="replace")
    values = []
    for key in ("VERSION", "PATCHLEVEL", "SUBLEVEL"):
        match = re.search(rf"^{key}\s*=\s*(\d+)\s*$", text, re.MULTILINE)
        if not match:
            raise IntegrationError(f"could not read {key} from {makefile}")
        values.append(int(match.group(1)))
    return tuple(values)  # type: ignore[return-value]

def add_after_anchor(text: str, anchor: str, insertion: str, label: str) -> str:
    if insertion.strip() in text:
        return text
    if anchor not in text:
        raise IntegrationError(f"expected integration anchor missing in {label}: {anchor!r}")
    return text.replace(anchor, anchor + insertion, 1)

def install(kernel_src: Path, repo_root: Path, scope: int) -> tuple[int, int, int]:
    kernel_src, repo_root = kernel_src.resolve(), repo_root.resolve()
    version = kernel_version(kernel_src)
    if version[:2] != (7, 2):
        raise IntegrationError(f"unsupported kernel {version}; this integration targets Linux 7.2.x")
    if scope not in range(4):
        raise IntegrationError("ptrace scope must be 0, 1, 2, or 3")
    kconfig, makefile = kernel_src / "security/Kconfig", kernel_src / "security/Makefile"
    if not kconfig.is_file() or not makefile.is_file():
        raise IntegrationError("missing security/Kconfig or security/Makefile")
    ktext = kconfig.read_text(encoding="utf-8")
    ktext = add_after_anchor(ktext, 'source "security/integrity/Kconfig"',
                             '\nsource "security/mshield/Kconfig"', str(kconfig))
    mtext = makefile.read_text(encoding="utf-8")
    # Whitespace differs between kernel versions/downstream patchsets; match Yama's object line.
    if "obj-$(CONFIG_SECURITY_MSHIELD)" not in mtext:
        match = re.search(r"^obj-\$\(CONFIG_SECURITY_YAMA\)\s*\+=\s*yama/\s*$",
                          mtext, re.MULTILINE)
        if not match:
            raise IntegrationError(f"cannot locate Yama object entry in {makefile}")
        mtext = mtext[:match.end()] + "\nobj-$(CONFIG_SECURITY_MSHIELD)\t+= mshield/" + mtext[match.end():]
    target = kernel_src / "security/mshield"
    target.mkdir(parents=True, exist_ok=True)
    source_dir = repo_root / "kernel/mshield"
    for name in ("Kconfig", "Makefile", "mshield_lsm.c"):
        shutil.copy2(source_dir / name, target / name)
    template = (source_dir / "mshield_policy.h.in").read_text(encoding="utf-8")
    generated = template.replace("@MSHIELD_DEFAULT_PTRACE_SCOPE@", str(scope))
    if "@MSHIELD_DEFAULT_PTRACE_SCOPE@" in generated:
        raise IntegrationError("failed to generate policy header")
    (target / "mshield_policy.h").write_text(generated, encoding="utf-8")
    kconfig.write_text(ktext, encoding="utf-8")
    makefile.write_text(mtext, encoding="utf-8")
    return version

def configure(config_path: Path) -> None:
    if not config_path.is_file():
        raise IntegrationError(f"kernel config not found: {config_path}")
    lines = config_path.read_text(encoding="utf-8").splitlines()
    if "CONFIG_SECURITY=y" not in lines:
        raise IntegrationError("MShield requires CONFIG_SECURITY=y")
    def set_symbol(name: str, value: str) -> None:
        pattern = re.compile(rf"^(?:{re.escape(name)}=.*|# {re.escape(name)} is not set)$")
        for i, line in enumerate(lines):
            if pattern.match(line):
                lines[i] = f"{name}={value}"
                return
        lines.append(f"{name}={value}")
    set_symbol("CONFIG_SECURITY_MSHIELD", "y")
    lsm_line = next((line for line in lines if line.startswith("CONFIG_LSM=")), None)
    if lsm_line is None:
        raise IntegrationError(
            "CONFIG_LSM is missing; run make olddefconfig with the intended kernel config first"
        )
    match = re.fullmatch(r'CONFIG_LSM="(.*)"', lsm_line)
    if not match:
        raise IntegrationError(f"unexpected CONFIG_LSM syntax: {lsm_line}")
    entries = [x.strip() for x in match.group(1).split(",") if x.strip()]
    if "selinux" in entries and "CONFIG_SECURITY_SELINUX=y" not in lines:
        raise IntegrationError(
            "CONFIG_LSM selects selinux, but CONFIG_SECURITY_SELINUX=y is not enabled"
        )
    if "mshield" not in entries:
        entries.insert(entries.index("yama") + 1, "mshield") if "yama" in entries else entries.append("mshield")
    set_symbol("CONFIG_LSM", '"' + ",".join(entries) + '"')
    config_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    ip = sub.add_parser("install")
    ip.add_argument("--kernel-src", type=Path, required=True)
    ip.add_argument("--repo-root", type=Path, required=True)
    ip.add_argument("--scope", type=int, required=True)
    cp = sub.add_parser("configure")
    cp.add_argument("--config", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "install":
            version = install(args.kernel_src, args.repo_root, args.scope)
            print(f"MShield integrated into Linux {'.'.join(map(str, version))}; default scope={args.scope}")
        else:
            configure(args.config)
            print(f"Enabled MShield in {args.config}")
    except (IntegrationError, OSError) as exc:
        print(f"integrate_kernel.py: error: {exc}", file=sys.stderr)
        return 2
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
