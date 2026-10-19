# MShield policy reference

## Format

UTF-8 text. Blank lines and lines beginning with `#` are ignored. Each setting is written once as `name=value`. The only supported setting is `ptrace_scope=1`. Unknown settings, duplicate keys, missing settings, and invalid values are rejected.

## Scope values

| Value | Name | ptrace attach | `PTRACE_TRACEME` |
| ---: | --- | --- | --- |
| 0 | Off | No extra MShield restriction | No extra MShield restriction |
| 1 | Descendants | Descendant or `CAP_SYS_PTRACE` in target user namespace | No extra restriction |
| 2 | Capability only | Requires `CAP_SYS_PTRACE` in target user namespace | Requires parent capability check |
| 3 | Deny all | Denied | Denied |

Normal Linux ptrace checks and other LSMs still apply. Scope 0 does not mean ptrace is universally allowed.

## Profiles

- `policies/default.conf`: scope 1 for general desktop use.
- `policies/restricted.conf`: scope 2 for capability-gated tracing.
- `policies/locked-down.conf`: scope 3 for systems that do not need ptrace.
- `policies/development.conf`: scope 0 for development and compatibility testing.

## Commands

```bash
python3 tools/mshield_policy.py check policies/default.conf
python3 tools/mshield_policy.py cmdline policies/locked-down.conf
python3 tools/mshield_policy.py scope policies/restricted.conf
python3 tools/mshield_policy.py list
```

The build compiles the selected scope as the default. A boot parameter can override it. Start with scope 1 and test workloads; scopes 2 and 3 may disrupt debuggers, crash handlers, profilers, and desktop tools. The build does not alter the bootloader.
