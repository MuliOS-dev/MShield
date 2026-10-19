# Testing MShield

## Automated checks

```bash
./build.sh --test
python3 tools/mshield_policy.py check policies/default.conf
bash -n build.sh
```

The test suite covers policy parsing and the source integration helper using a synthetic kernel tree. It does not prove the C implementation compiles or enforces policy correctly.

## Full build

Use a dedicated Linux 7.2.x source tree with the same patchset and configuration intended for MuliOS. Run as a regular user, not root. Before booting, verify `CONFIG_SECURITY=y`, `CONFIG_SECURITY_MSHIELD=y`, `CONFIG_LSM` contains `mshield`, and that the image exists.

## Runtime test matrix

Test in a disposable VM. Exact results can depend on Yama, capabilities, namespaces and standard ptrace checks.

| Scope | Test | Expected MShield decision |
| ---: | --- | --- |
| 0 | Otherwise-permitted unrelated attach | No additional MShield denial |
| 1 | Process attaches to its child | Allow |
| 1 | Unprivileged process attaches to unrelated process | Deny |
| 1 | Tracer with `CAP_SYS_PTRACE` attaches across ancestry | Allow by MShield |
| 2 | Unprivileged attach, even to child | Deny |
| 2 | Tracer with target-namespace `CAP_SYS_PTRACE` | Allow by MShield |
| 3 | Any ptrace attach | Deny |
| 3 | Child calls `PTRACE_TRACEME` | Deny |

A MShield allow decision does not guarantee success; DAC or another LSM may still deny it.

## Verify activation

```bash
cat /sys/kernel/security/lsm
journalctl -k -b | grep -i MShield
tools/mshieldctl status
```

Confirm `mshield` appears in the active list and the log shows the effective scope. Test debuggers, profilers, crash handlers, browser isolation, development tools and recovery by booting a known-good kernel. A clean build is not a security audit.
