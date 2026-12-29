# MShield policy reference

## Format and compatibility

Policy files are UTF-8 text. Blank lines and lines beginning with `#` are ignored. Each setting is written once as `name=value`. Unknown settings, duplicate keys, missing `ptrace_scope`, and values outside `0..3` are rejected.

- `ptrace_scope` is required and governs ptrace attach plus `PTRACE_TRACEME`.
- `ptrace_read_scope` is optional and governs access checks that arrive at the LSM hook with `PTRACE_MODE_READ`. If omitted, it defaults to `0` for backward compatibility.

Read-scope enforcement only applies to kernel interfaces that invoke the `PTRACE_MODE_READ` check. It is not a general procfs policy and does not replace DAC or other LSMs.

## Scope values

The same values apply to both settings:

| Value | Name | Access decision added by MShield |
| ---: | --- | --- |
| 0 | Off | No additional restriction |
| 1 | Descendants | Allow descendants of the calling process, or a caller with `CAP_SYS_PTRACE` in the target's user namespace |
| 2 | Capability only | Require `CAP_SYS_PTRACE` in the target's user namespace |
| 3 | Deny all | Deny the operation |

For `ptrace_scope`, scope 1 allows `PTRACE_TRACEME` because the requested tracer is the caller's parent; scope 2 requires the parent capability check; scope 3 denies it. The normal Linux ptrace checks and other LSMs still apply. Scope 0 does not mean ptrace is universally allowed.

## Profiles

- `policies/default.conf`: scope 1 attach policy; read restrictions remain off for desktop compatibility.
- `policies/restricted.conf`: capability-gated attach and read access.
- `policies/locked-down.conf`: denies attach and `PTRACE_TRACEME`, and denies MShield-governed read checks. This can break monitoring, procfs consumers and debugging tools.
- `policies/development.conf`: no additional restriction.
- `policies/hardened.conf`: descendant-or-capability restrictions for attach and read checks. May break process monitors and applications that inspect unrelated processes.

MuliOS's kernel package builds use the default policy for Generic, Game, Code, AI, Study, and Server. The Privacy profile uses `hardened.conf`, which enables scope 1 for read-mode checks as well as attach. This limits cross-process inspection while allowing descendants and callers with target-namespace `CAP_SYS_PTRACE`; test monitoring and desktop workflows before deploying that profile.

## Commands

```bash
python3 tools/mshield_policy.py check policies/default.conf
python3 tools/mshield_policy.py cmdline policies/locked-down.conf
python3 tools/mshield_policy.py scope policies/restricted.conf
python3 tools/mshield_policy.py read-scope policies/restricted.conf
python3 tools/mshield_policy.py list
```

The build compiles the selected policy as the minimum scope. Boot-time parameters `mshield.ptrace_scope=0..3` and `mshield.read_scope=0..3` can raise that scope for one boot. Requests below the compiled value are ignored and logged, so boot arguments cannot weaken the selected policy. Use a separately built development policy when reduced protection is required. The build does not alter the bootloader.
